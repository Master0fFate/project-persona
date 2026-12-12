**QA result — Fail. Block release.**

- **09:00 — Missing proof status.** Dispatch saw “Delivered” while the server had no photo. Show “Proof pending” separately until the server confirms receipt for that parcel.
- **09:04 — Wrong parcel.** After the stops changed order, the server attached photo E to #47 Oak. #31 Elm had no proof. Link each photo to the parcel ID at capture.
- **09:05 — Duplicate billing records.** After the retry, the export showed two charge IDs for one handover of #31. Allow only one billable delivery per parcel. The log does not confirm two payments.

**Retest**

1. Photograph #31 offline. Check that dispatch shows proof pending.
2. Move #47 ahead of #31. Reconnect and drop the server reply after it saves E.
3. Before retry, verify that dispatch shows proof received for #31 only.
4. Retry twice. Verify one copy of E on #31, none on #47, and one billing row for #31.
