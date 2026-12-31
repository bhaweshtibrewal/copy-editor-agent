# Your voice as a card

Taking out bad habits leaves clean text that could be anybody's. The card holds what makes it yours, measured from pieces you wrote.

## Make it

1. Take 5 to 10 pieces you wrote yourself, best from before you used a writing tool: posts, long emails, articles of the same kind. At
   least 3 pieces and 400 words, or the script stops. An export works too (`posts.csv --text-col text`).
2. `python3 S/voice_card.py own/ --out voice-card.md`
3. Read it. Add two lines by hand: words you would never use and what you never joke about. A script cannot know that.

## Use it

`python3 S/voice_card.py own/ --draft draft.md` lists where the draft leaves your range. Then rewrite these places only:

| It says | Do |
|---|---|
| Sentences too long, too few short ones | Cut at the "and" or the "which". Put one short sentence after each long one, if that is what you do |
| No questions, yours have some | Turn the point of one paragraph into the question a reader has |
| No apostrophes, yours have many | "do not" becomes "don't" where you would say it |
| A paragraph heavier than your heaviest | One thought per paragraph. The second goes or gets its own |
| Long words you never used | For each: would you say it to a customer? If not, the plain word |
| Colons, brackets or dashes you never use | A full stop |
| Three sentences with the same first word | Start the second with the thing, not with the person |

Never copy your old sentences into a new text and never add a fact to reach a number. The range is a guard rail, not a target.

## How far to trust it

Tried on 31 December 2026 with four essay writers whose books are free to read (Benjamin Franklin, Henry David Thoreau, Jerome K. Jerome, G. K.
Chesterton), nine pieces each, in lengths of about 300 and 800 words:

- A writer's own piece, left out and then compared with the other eight: 0.8 habits outside on average, 4 at most.
- A piece by one of the other three: 1.9 on average.

So one or two places outside mean nothing. Three or more are worth a look. It cannot prove who wrote a text and it must never be used to accuse
somebody. The test was in English. Other languages with spaces between words use the same counts and were not tried.

## In a chat with no scripts

Paste three of your pieces and the draft. Count for each: words per sentence (typical, shortest, longest), questions, sentences of 6 words or
fewer, the first word of each sentence. Write the lowest and highest of yours next to the draft. Rewrite only what is outside.
