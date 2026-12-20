# Android host and application modules

The [Android host](https://github.com/hehmde-lab/hehmde-lab-mobile) must provide access to all web applications available to the user through the platform portal, even in an APK with zero application modules. Applications can supply optional modules for device features such as background uploads. Use [hehmde-mobile](../../.agents/skills/hehmde-mobile/SKILL.md) when implementing, testing or reviewing this integration.

## Who owns each part

| Concern | Android host | Application repository |
| --- | --- | --- |
| Web access | Launch the configured HTTPS portal in a browser Custom Tab. Keep the portal available regardless of installed extensions. | Deploy the full web UI, including responsive layouts, navigation, uploads and downloads. The backend authorizes each operation. |
| Optional extension UI | Isolated WebView origins for packaged assets and a main-frame bridge | Extension screens, translations and app-specific assets |
| Native requests | OAuth sign-in, token renewal, protected credential storage, account binding and routing to the registered API base | The adapter's `WebApi` policy, permitted relative paths and methods, app-specific headers and response checks |
| Device features | SDK interfaces, scoped file access, worker registration and cleanup when a module disappears | Native adapters, feature libraries, requested capabilities, stable worker IDs, migrations and cleanup of app data |
| Build and distribution | Generic module resolution, registry generation, artifact verification, APK assembly, signing and distribution | Module manifest, local project descriptor, debug data, module tests and publication of versioned Android libraries with checksums |

Keep application IDs, routes, feature names, permission decisions and fixtures specific to a product in its repository or the external release configuration. A new module that fits the SDK needs no host source change. When a feature needs a new shared capability, define the SDK contract and host safeguards first, then implement the product behavior in the module. Check compatibility with existing modules.

## Web access

Home Platform registers each web application and its launch URL. The Authentik portal discovers applications for the signed-in browser account. The browser opens the deployed site with its ordinary session and security controls. Adding an authorized site or updating its UI requires no APK rebuild, mobile OAuth client or module registry entry.

Keep the native bridge and native credentials out of the portal and remote pages. Closing a tab does not sign out of the browser. Treat browser sign-out and native grant revocation separately.

## Optional device features

1. **Package the module.** For development, supply an external local project descriptor. For releases, maintainers review the module revisions, library digests, dependencies, workers and capabilities outside the host checkout. The build verifies the selected libraries and packages them into the APK. Changing the selection requires a new APK. Native libraries share the Android sandbox, so each needs review.
2. **Register access.** The application declares mobile access and its API route in `platform-values.yaml`. Home Platform provisions the client and enforces gateway access under the [platform contract](platform-contract.md). Keep the public API base consistent with the release configuration. Enabling the route cannot install a module.
3. **Authorize the native account.** Check packaged extensions against the native account's authorized catalog. The backend checks identity, membership and resource permissions independently. A missing or revoked native grant must leave ordinary web access governed by the browser account's permissions.

For example, when adding background uploads, the application owns the upload protocol, queue and retry behavior. The host supplies account-bound requests and worker lifecycle support. The application must keep native-only operations out of its web request policy. Test that a different account cannot resume the original user's queue.

See the [host integration guide](https://github.com/hehmde-lab/hehmde-lab-mobile/blob/main/README.md) and [release procedure](https://github.com/hehmde-lab/hehmde-lab-mobile/blob/main/docs/releases.md) for build inputs and release checks.
