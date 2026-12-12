# Green Electric account onboarding

## Status

Green Electric HVAC 0.1.0 opens [manual setup](INSTALLATION.md#manual-setup)
directly. The account flow is hidden because no provisioning endpoint is
configured. This document describes the design and requirements for a future
release.

## Why a dedicated flow is required

The supported air conditioners are enrolled through a manufacturer-specific
Green Electric app and OEM cloud partition. The account and QR-code workflow is
not interchangeable with the standard consumer apps. This project therefore
has its own account flow, strict product-ID filter, and Home Assistant domain.

Local communication requires a device ID and per-device local key. Reusable OEM
application signing material must not be distributed in the public HACS
package, source tree, browser code, or release artifacts.

## Planned user flow

1. Select Green Electric account setup.
2. Enter the email address and numeric calling code used by the manufacturer
   app.
3. Request and enter the short-lived verification code.
4. Select a returned Green Electric unit with the supported product ID.
5. Store only its local connection material in Home Assistant.
6. Discard account, verification-code, and cloud-session state.
7. Continue control directly on the local network.

## Provisioning boundary

The external service is deliberately not a general-purpose cloud proxy. It may
expose only the fixed start and complete operations needed for onboarding. It
must enforce short-lived challenges, rate limits, supported-product filtering,
TLS, secret rotation, redacted logging, and deletion of transient state.

The service operator, processed fields, retention, and incident channel must be
disclosed before public activation. End users must not need ADB, root access,
packet capture, or APK analysis.

## Release gate

Before enabling account setup, test a clean install, expiry, cancellation,
rejection, re-pairing and secret rotation. Verify the English and German texts
against the service, complete a security review and check the source and
artifacts for shared secrets. Run HACS, hassfest, lint, unit, integration and
upgrade checks.
