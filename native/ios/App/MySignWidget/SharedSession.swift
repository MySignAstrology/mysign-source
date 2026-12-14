import Foundation
import Security

/// The session token, shared between the app and its widget through one
/// Keychain access group. It stays on this device and out of backups.
///
/// Tokens saved before the widget existed sit in the app's own group. `read`
/// finds either; `save` always writes to the shared one, so a signed-in phone
/// moves over the next time the app opens (TokenStore.get).
enum SharedSession {
    static let group = "P6KRCT46JL.app.mysign.shared"
    private static let base: [String: Any] = [
        kSecClass as String: kSecClassGenericPassword,
        kSecAttrService as String: "app.mysign.ios.session",
        kSecAttrAccount as String: "session"
    ]

    struct Session {
        let token: String
        /// Kept in the shared group, where the widget can read it.
        let shared: Bool
        /// The server the app signed in to, if the app said (TokenStore.set).
        let api: String?
    }

    static func read() -> Session? {
        var lookup = base
        lookup[kSecReturnData as String] = true
        lookup[kSecReturnAttributes as String] = true
        lookup[kSecMatchLimit as String] = kSecMatchLimitOne
        var found: AnyObject?
        guard SecItemCopyMatching(lookup as CFDictionary, &found) == errSecSuccess,
              let item = found as? [String: Any],
              let data = item[kSecValueData as String] as? Data,
              let token = String(data: data, encoding: .utf8), !token.isEmpty else { return nil }
        return Session(token: token,
                       shared: (item[kSecAttrAccessGroup as String] as? String) == group,
                       api: server(item[kSecAttrLabel as String] as? String))
    }

    @discardableResult
    static func save(_ token: String, api: String? = nil) -> OSStatus {
        clear()
        var item = base
        item[kSecValueData as String] = Data(token.utf8)
        if let api = server(api) { item[kSecAttrLabel as String] = api }
        item[kSecAttrAccessible as String] = kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly
        var shared = item
        shared[kSecAttrAccessGroup as String] = group
        let status = SecItemAdd(shared as CFDictionary, nil)
        // A build without the shared group (a simulator run without signing)
        // still keeps her signed in; only the widget goes without.
        return status == errSecSuccess ? status : SecItemAdd(item as CFDictionary, nil)
    }

    /// Only a web address (http or https) with a host and nothing after it.
    static func server(_ s: String?) -> String? {
        guard let s = s, let u = URLComponents(string: s), let scheme = u.scheme?.lowercased(),
              scheme == "https" || scheme == "http", let host = u.host, !host.isEmpty,
              u.path.isEmpty || u.path == "/", u.query == nil, u.user == nil else { return nil }
        return s.hasSuffix("/") ? String(s.dropLast()) : s
    }

    /// Every copy, in every group this process can reach.
    static func clear() {
        SecItemDelete(base as CFDictionary)
    }
}
