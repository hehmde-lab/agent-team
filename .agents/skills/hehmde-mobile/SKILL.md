---
name: hehmde-mobile
description: Use for Hehmde Lab Android host, SDK, application modules, WebView bridge, native workers, mobile gateway integration and APK release work or review. Skip browser-only responsive layouts.
---

# Work on the Android host and application modules

Use `hehmde-task-context` and [mobile responsibilities](../../../docs/organization/mobile.md). Start in the repository that owns the requested behavior. Read the host and application instructions when a change crosses their interface. For identity, routing or provisioning, check the [platform contract](../../../docs/organization/platform-contract.md), application values and Home Platform implementation.

## Locate the change

- For a missing app, check the build's selected modules and generated registry, then the signed-in account's catalog and gateway registration. For a denied operation, trace the bridge policy, account binding and backend authorization separately.
- For a product feature, follow its manifest, web entry, adapter and backend in the application repository. Keep product-specific behavior and local fixtures there. Extend the shared SDK only for a reusable capability. Check affected consumers before changing an interface.
- For packaging, distinguish trusted local projects from externally reviewed release inputs. Verify the actual manifest, artifact digests, dependencies, workers and capabilities. Reject mismatches. Never grant capabilities solely because a module requests them.

## Verify the affected boundary

Use `hehmde-security` for access and device capabilities. Check an allowed request and relevant denials, including another account, an unapproved destination or a native-only action attempted through the web bridge. Keep credentials out of JavaScript and Gradle inputs.

Follow the host's local checks and the application's module tests. For integration changes, compare a fixture-only build with a build using the application's external descriptor. Exercise affected flows on an emulator or device. For resolver changes, also package an unrelated module and reject invalid registry inputs. For upgrades, check persisted account data, work IDs and removal cleanup.

Use `hehmde-result-verification` to distinguish local builds, signed APKs and live access checks. Follow the host release procedure for distribution and obtain independent review for permission or release ownership changes.
