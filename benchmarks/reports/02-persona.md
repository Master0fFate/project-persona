**Block release. Pause billing for parcel #31.**

- **Wrong proof.** At 09:01, dispatch moved #47 Oak ahead of #31 Elm. At 09:04, the server stored Elm’s photo E on Oak. Elm had no proof.
- **Duplicate billing entries.** After a lost reply and retry, the 09:05 export showed two charge IDs for one #31 delivery. Actual payment is unknown.
- **Unclear status.** At 09:00, dispatch saw “Delivered” without an upload indicator. The server had no photo.

**Retest before release**

Repeat the offline delivery with and without reordering. Test each sequence twice. Return the first reply normally. In the second run, drop the reply and retry.

1. Mobile and server engineers should compare queued, sent and stored parcel IDs. Photo E must appear only on #31.
2. Billing engineers should compare saved charges with exports before and after retry. Both must show one charge for #31.
3. Dispatch must see “Proof pending” until the server confirms receipt for #31, then “Proof received.”

Sequential simulation only. Miles Reed reviewed courier actions, Petra Havel reviewed retries, and Sam Rivera designed controls.
