# Android host and application modules

The [Android host](https://github.com/hehmde-lab/hehmde-lab-mobile) runs the same way regardless of which applications a release includes. Each application repository supplies its own module. Use [hehmde-mobile](../../.agents/skills/hehmde-mobile/SKILL.md) when implementing, testing or reviewing this integration.

## Who owns each part

| Concern | Android host | Application repository |
| --- | --- | --- |
| User interface | App selection, navigation, isolated WebView origins and the main-frame bridge | Application screens, translations, mobile web assets and a separate browser build without device actions |
| Authentication and requests | Browser sign-in, token renewal, protected credential storage, account binding and routing to the registered API base | The adapter's `WebApi` policy, permitted relative paths and methods, app-specific headers and response checks. The backend authorizes every operation on the requested resource. |
| Device features | SDK interfaces, scoped file access, worker registration and cleanup when a module disappears | Native adapters, feature libraries, requested capabilities, stable worker IDs, migrations and cleanup of app data |
| Build and distribution | Generic module resolution, registry generation, artifact verification, APK assembly, signing and distribution | Module manifest, local project descriptor, debug data, module tests and publication of versioned Android libraries with checksums |

Keep application IDs, routes, feature names, permission decisions and fixtures specific to a product in its repository or the external release configuration. A new module that fits the SDK needs no host source change. When a feature needs a new shared capability, define the SDK contract and host safeguards first, then implement the product behavior in the module. Check compatibility with existing modules.

## How an application becomes available

1. **Package the module.** For development, supply an external local project descriptor. For releases, maintainers review the module revisions, library digests, dependencies, workers and capabilities outside the host checkout. The build verifies the selected libraries and packages them into the APK. Changing the selection requires a new APK. Native libraries share the Android sandbox, so each needs review.
2. **Register access.** The application declares mobile access and its API route in `platform-values.yaml`. Home Platform provisions the client and enforces gateway access under the [platform contract](platform-contract.md). Keep the public API base consistent with the release configuration. Enabling the route cannot install a module.
3. **Authorize the account.** After sign-in the host offers only packaged modules present in the account's authorized catalog. The host keeps credentials out of JavaScript. The application backend checks identity, membership and resource permissions even when the module is visible.

For example, when adding background uploads, the application owns the upload protocol, queue and retry behavior. The host supplies account-bound requests and worker lifecycle support. The application must keep native-only operations out of its web request policy. Test that a different account cannot resume the original user's queue.

See the [host integration guide](https://github.com/hehmde-lab/hehmde-lab-mobile/blob/main/README.md) and [release procedure](https://github.com/hehmde-lab/hehmde-lab-mobile/blob/main/docs/releases.md) for build inputs and release checks.
