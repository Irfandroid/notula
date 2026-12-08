# Design

Notula is an **Operate** surface: the user comes to turn a transcript into a reviewable document. The interface should feel like a working desk, not a landing page. The design direction is a **recording desk**: a dark input bay on the left, a light minutes sheet on the right, and a highlighter yellow reserved for the claims a human should check.

## Tokens

```
--paper        #EEF2F4   cool working paper
--surface      #FBFCFD   minutes sheet
--ink          #14212B   primary text
--ink-2        #33434F   body text
--muted        #5D6B75   metadata
--line         #D5DEE4   hairlines
--navy         #0E1D28   transcript bay
--navy-2       #152A38   textarea
--blue         #2457E6   primary action / section numbers
--yellow       #F3C94B   highlighter / generate button
--coral        #D65A3A   owner tag
--green        #1F7A66   verified quote check
```

No cream. No soft gradients. No glass. The palette is a cool paper/navy pairing with one highlighter accent, chosen because the product is about marking up a document, not about warmth or lifestyle.

## Type

- **Schibsted Grotesk** for the interface and display. It is a workhorse grotesk with enough character at large sizes; the headline is tight and matter-of-fact.
- **Spline Sans Mono** for transcript text, metadata, counts, and quotes. It makes the source material visibly different from the generated minutes.

The scale is 11–56px. Body text is 13–15px. Metadata never drops below 10.5px; functional labels stay at 11px or above.

## Composition

- The page opens with a short thesis, not a full-screen hero: the tool is the point.
- The workspace is a two-column split, 43/57. The transcript bay is dark and fixed; the minutes sheet is light and scrolls.
- On mobile, the columns stack. The transcript comes first because it is the input.
- The empty state explains the three outputs in the same order the result uses: decisions, actions, open questions.
- The result is a document, not a dashboard: a title, a summary, numbered sections, and a footer that says “draft only”.

## Signature move

The yellow highlighter on each decision text. It is a solid background, not a gradient, and it is the one place the interface raises its voice. It marks the thing the human must verify. The loading line and the quote check are the only other motion; both respect `prefers-reduced-motion`.

## Interaction rules

- Generate is the only primary action. There is no secondary CTA competing with it.
- Copy is available at the top and bottom of a long result, but it is a quiet text button.
- The Method modal explains the boundary without leaving the page.
- Errors are inline, readable, and never replaced with a fake result.
- The provider badge is honest: if the key is missing, it says “not configured”.

## What was rejected

- A chat interface: this is a document transformation, not a conversation.
- A dashboard with charts: there is nothing to trend yet.
- Cream + serif + terracotta: the default “tasteful AI” look, and wrong for a working minutes tool.
- Ruled-paper skeuomorphism: the transcript is digital; the structure comes from typography, not fake stationery.
