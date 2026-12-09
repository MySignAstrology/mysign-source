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

    /// (token, inSharedGroup)
    static func read() -> (String, Bool)? {
        var lookup = base
        lookup[kSecReturnData as String] = true
        lookup[kSecReturnAttributes as String] = true
        lookup[kSecMatchLimit as String] = kSecMatchLimitOne
        var found: AnyObject?
        guard SecItemCopyMatching(lookup as CFDictionary, &found) == errSecSuccess,
              let item = found as? [String: Any],
              let data = item[kSecValueData as String] as? Data,
              let token = String(data: data, encoding: .utf8), !token.isEmpty else { return nil }
        return (token, (item[kSecAttrAccessGroup as String] as? String) == group)
    }

    @discardableResult
    static func save(_ token: String) -> OSStatus {
        clear()
        var item = base
        item[kSecValueData as String] = Data(token.utf8)
        item[kSecAttrAccessible as String] = kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly
        var shared = item
        shared[kSecAttrAccessGroup as String] = group
        let status = SecItemAdd(shared as CFDictionary, nil)
        // A build without the shared group (a simulator run without signing)
        // still keeps her signed in; only the widget goes without.
        return status == errSecSuccess ? status : SecItemAdd(item as CFDictionary, nil)
    }

    /// Every copy, in every group this process can reach.
    static func clear() {
        SecItemDelete(base as CFDictionary)
    }
}
