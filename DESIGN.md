# Design: the station board

Pakka looks like Indian station signage, not a notebook. An order is a departure, the customer's name is a name board, and the voice note is a tape pinned with where each detail was said.

## Colour

| Role | Value | Use |
| --- | --- | --- |
| Board yellow | `#ffc20e` | App bar, order name board, mic, primary highlights |
| Signal black | `#0f1419` | Text, borders, indicator panel, tab bar, platform numerals |
| Concrete | `#eceee9` | Page ground |
| Railway blue | `#0b3f91` | Focus rings, links, the active detail on the tape |
| Pakka green | `#0b7a3b` | Confirmed order, confirm button, tick |
| Signal red | `#c0211b` | Missing value, danger, recording mic |
| Check amber wash | `#fff3c4` | Details the owner must check |
| LED amber | `#ffb000` | Lettering on black (indicator, check tag) |

State is never colour alone: check carries an alert icon and a "Check" tag, missing carries a "Missing" tag, confirmed carries a tick.

## Type

Anek (Ek Type, SIL OFL), self-hosted. One family covers Latin, Devanagari and Kannada. Latin uses the width axis: names, times, headings and day plates set at 75% width and weight 800 like a signboard; everything the owner reads sits at normal width. Body 17 px, labels 13 to 15 px, board name up to 52 px.

## Components

- **Trilingual wordmark**: पक्का, Pakka, ಪಕ್ಕಾ in one bordered board, as on a station sign.
- **Name board**: yellow field, black outer border, inner rule, customer name large, received time and status in the strip below. A confirmed order shows a green Pakka plate that flips in once and draws its tick.
- **Indicator**: black panel with amber lettering for tomorrow's deliveries and pending advance, with a read-aloud button.
- **Departures list**: one black day plate per delivery day, soonest first; each row leads with the time in condensed type, then name, item and a status tag.
- **Voice tape**: one chip per extracted detail placed where it was said, with a span beneath for its extent. For audio notes the axis is seconds and a red head follows playback; for typed or dictated notes the axis is position in the message. Rows below carry the same actions for keyboard and screen readers.
- **Platform numerals**: the steps (ask, fix, confirm) are numbered black squares with yellow numerals.
- **Voice box**: bordered field with the yellow mic inside it; red and breathing while listening.
- **Tab bar** (phones): black, yellow active tab with a top rule, raised yellow "New". Top navigation on 900 px and wider.

## Layout

Phones: single column; on an order the details come first, then the steps, then the transcript. 900 px and wider: two columns (list and steps left or right, sticky side column).

## Motion

One authored moment: the Pakka plate flips down like a flap and the tick draws. The mic breathes while recording. Reduced motion removes both.

## Do not

Return to the ledger look (ballpoint blue, red margin line, rubber stamp). No hard offset shadows, no gradient text, no side-stripe borders, no icon-tile card grids.
