# Safety Boundaries

The system is a local preparation assistant, not an autonomous purchasing bot.

Mandatory human actions:

- Login and identity verification.
- CAPTCHA or slider interactions.
- Queue and risk-control decisions.
- Final review and order submission.
- Payment.

Immediate stop states:

- CAPTCHA or slider.
- Queue, traffic-control, or waiting room.
- Risk-control or abnormal-access message.
- Login expiration.
- Unknown page structure.
- No allowlisted date, session, ticket, quantity, or attendee.

Never add generic browser scripting, network replay, private API, high-frequency
refresh, multi-account, or concurrent-task capabilities.

Models receive a redacted DOM summary. Vision-capable services may also receive
a masked screenshot; DeepSeek and other text-only services use DOM-only mode.
It may return only a current page stage, confidence, reason, and an ephemeral
candidate ID. Local code must revalidate official domain, fingerprint, control
kind, visibility, enabled state, availability, and allowlisted text before a
click.
