import Capacitor
import Foundation
import WidgetKit

// The session token, in the Keychain, shared with the Home Screen widget
// (MySignWidget/SharedSession.swift). It stays on this device and out of backups.
@objc(TokenStore)
public class TokenStore: CAPPlugin, CAPBridgedPlugin {
    public let identifier = "TokenStore"
    public let jsName = "TokenStore"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "get", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "set", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "clear", returnType: CAPPluginReturnPromise)
    ]

    @objc func get(_ call: CAPPluginCall) {
        guard let (token, shared) = SharedSession.read() else {
            call.resolve([:])
            return
        }
        // Saved before the widget existed: move it where the widget can read it.
        if !shared {
            SharedSession.save(token)
            reloadWidgets()
        }
        call.resolve(["token": token])
    }

    @objc func set(_ call: CAPPluginCall) {
        guard let token = call.getString("token"), !token.isEmpty else {
            call.reject("token is required")
            return
        }
        let status = SharedSession.save(token)
        reloadWidgets()
        if status == errSecSuccess {
            call.resolve()
        } else {
            call.reject("keychain error \(status)")
        }
    }

    @objc func clear(_ call: CAPPluginCall) {
        SharedSession.clear()
        reloadWidgets()
        call.resolve()
    }

    private func reloadWidgets() {
        if #available(iOS 14.0, *) {
            WidgetCenter.shared.reloadAllTimelines()
        }
    }
}
