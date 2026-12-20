---
name: hehmde-mobile
description: Use for Hehmde Lab Android host, SDK, application modules, WebView bridge, native workers, mobile gateway integration and APK release work or review. Skip browser-only responsive layouts.
---

# Work on the Android host and application modules

Use `hehmde-task-context` and [mobile responsibilities](../../../docs/organization/mobile.md). Start in the repository that owns the requested behavior. Read the host and application instructions when a change crosses their interface. For identity, routing or provisioning, check the [platform contract](../../../docs/organization/platform-contract.md), application values and Home Platform implementation.

## Locate the change

- For a missing web app, check the configured HTTPS portal, browser account, application launch URL and gateway policy. Web access must work with zero modules. Keep remote pages in the browser without access to the native bridge. Fix ordinary web features in the deployed application.
- For a missing native feature, check the optional module selection, generated registry, native account's catalog and mobile gateway registration. Trace the packaged entry, adapter policy and backend authorization in the application repository. Keep product behavior and fixtures there. Extend the SDK only for a reusable capability.
- For packaging, distinguish trusted local projects from externally reviewed release inputs. Verify the actual manifest, artifact digests, dependencies, workers and capabilities. Reject mismatches. Never grant capabilities solely because a module requests them.

## Verify the affected boundary

Use `hehmde-security` for access and device capabilities. Check an allowed request and relevant denials, including another account, an unapproved destination or a native-only action attempted through the web bridge. Keep credentials out of JavaScript and Gradle inputs.

Follow the host's local checks and the application's module tests. For integration changes, compare a portal-only build with a combined build using the application's external descriptor. Check web access before native sign-in and after native denial. Test the same web operation in the ordinary browser and the Custom Tab. Offline fixtures cannot establish portal access. Exercise affected flows on an emulator or device. For resolver changes, also package an unrelated module and reject invalid registry inputs. For upgrades, check persisted account data, work IDs and removal cleanup.

Use `hehmde-result-verification` to distinguish local builds, signed APKs and live access checks. Follow the host release procedure for distribution and obtain independent review for permission or release ownership changes.
