import Capacitor
import UIKit

// iOS 27 stops apps that don't use the scene lifecycle at launch. The window
// comes from Main.storyboard (Info.plist); links opening the app pass on to
// Capacitor as they would through AppDelegate.
class SceneDelegate: UIResponder, UIWindowSceneDelegate {
    var window: UIWindow?

    func scene(_ scene: UIScene, willConnectTo session: UISceneSession, options connectionOptions: UIScene.ConnectionOptions) {
        // Opened from the widget while the app was closed.
        for context in connectionOptions.urlContexts where Self.fromWidget(context.url) {
            Self.openFromWidget(context.url)
        }
    }

    func scene(_ scene: UIScene, openURLContexts URLContexts: Set<UIOpenURLContext>) {
        for context in URLContexts {
            if Self.fromWidget(context.url) {
                Self.openFromWidget(context.url)
                continue
            }
            _ = ApplicationDelegateProxy.shared.application(UIApplication.shared, open: context.url, options: [:])
        }
    }

    // A widget tap is "mysign://open?to=/app?p=…". The path takes the same road
    // as a tapped notification's, and the same check (PushCenter.route).
    static func fromWidget(_ url: URL) -> Bool {
        url.scheme == "mysign" && url.host == "open"
    }

    static func openFromWidget(_ url: URL) {
        let to = URLComponents(url: url, resolvingAgainstBaseURL: false)?
            .queryItems?.first(where: { $0.name == "to" })?.value ?? "/app"
        PushCenter.shared.opened(["url": to])
    }

    func scene(_ scene: UIScene, continue userActivity: NSUserActivity) {
        _ = ApplicationDelegateProxy.shared.application(UIApplication.shared, continue: userActivity) { _ in }
    }
}
