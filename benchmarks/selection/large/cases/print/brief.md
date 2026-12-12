# North Quay Print

A ticket describes one job on one stock. Use Python 3.12. Call
`subject.evaluate(case)` with a single JSON object. The function returns a new
JSON object. The shop uses integer arithmetic. All distances on the ticket and
in the result are in tenths of a millimetre. The shop treats the binding edge as
the left edge. The file has already been checked for format and missing fields.

## Required input

| Field | Value |
|---|---|
| trim, trim_box | Requested and measured finished dimensions. Each is a pair of positive integers in width, height order. |
| edge_ink | Four Boolean values for artwork that goes to the edge. |
| bleed, safe | Four nonnegative integers each. The first array gives the artwork extension. The second gives the distance to the nearest live content. |
| border, border_width | Boolean for a printed border and its nonnegative width. |
| binding | loose, saddle, perfect or wire |
| pages, copies | Positive integers. Include all pages in reading order. A separate cover is outside this ticket. |
| duplex, allow_blanks | Boolean values for two-sided printing and permission to add blank pages. |
| stock, gsm | silk, gloss, uncoated or recycled and a positive integer mass in grams per square metre. |
| finish | none, matt_film, gloss_film or spot_uv |
| varnish_gap | Nonnegative distance from varnish to the protected edge. |
| score_layer, die_cut | Boolean values for a supplied score layer and a required die cut. |
| knife_gap | Nonnegative clearance to the cutting rule. |
| spot_inks | Number of additional inks, from 0 to 2. |
| cmyk | Four integer percentages from 0 to 100 for the heaviest combined ink area. |
| images | Array of zero or more objects. Each has kind (tone or line), native (positive integer dots per inch) and scale (positive integer placement percentage). |

Four-edge arrays use inside, head, outside, foot order. Supply all fields,
including those for unused options.

## Result

Compare the complete JSON value. Array order matters. Object key order does
not matter.

- `errors` and `holds` list the findings in inspection order. `status` is
  `stop` for any error, `review` for holds alone and `release` for a clear ticket.
- `press` names the route. `blanks` counts added pages. `block` is the thickness of
  a bound job or null for a loose job. `creep`, `wire` and `spine` give the
  compensation, wire diameter and cover spine width. Zero means no allowance
  or no matching wire.
- `dpi` maps each image class present to its lowest effective resolution.
- `up` counts panels per press sheet. `orientation` gives the panel direction.
  A saddle panel is a spread.
- `net`, `setup`, `waste` and `sheets` count production sheets, setup sheets,
  spoilage and total stock. If no panel fits, the direction and sheet counts
  are null. The shop calculates all available estimates even for a stopped job.

Run `pool.cases()` to get the job pool. Each item is one complete ticket.
