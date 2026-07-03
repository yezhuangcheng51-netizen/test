# Task Schema

Required fields:

- `platform`: `damai` or `bilibili`.
- `eventUrl`: official platform URL.
- `saleAt`: ISO-8601 date and time.
- `quantity`: fixed to `1` in the visual-recognition release.
- `datePriorities`: ordered allowlist.
- `sessionPriorities`: ordered allowlist.
- `ticketPriorities`: ordered allowlist.
- `attendeeDisplayNames`: exactly one platform-saved display name.
- `stopAt`: always `before_submit`.
- `manualLoginConfirmed`: must be true.
- `realPageMode`: false by default.
- `platformRulesConfirmed`: required when realPageMode is true.

The assistant may downgrade only inside the supplied priority lists. If no
allowlisted option is available, stop and ask the user.

At sale time, the application may reload the visible official event page at
most 15 times, using an 800–1300 ms interval. CAPTCHA, queues, risk controls,
expired login, unknown pages, or non-official navigation stop the remaining
attempts immediately.
