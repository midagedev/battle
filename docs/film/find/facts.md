# What is said in the film of battle 0.4.1, and why it is true

Every word that the film writes itself is in the first column; `python3 check.py` refuses any other.

| On screen | Why it is true |
| --- | --- |
| Demo sessions. | All conversations, projects, pictures and answers are made up (`talks.txt`, `pictures.py`, `week.py`, `examples/film41_turn.rt`). No agent and no model ran. |
| One of them is done. | The scene: of eight sessions one has ended its turn, and stands still. |
| It is waiting for you. | It has said its last word and does nothing until somebody speaks to it. Its row says so: "Your turn 9m". |
| You remember what. | The scene: the one line that is still lit. It says nothing about the memory of whoever looks. |
| Not where. | The same sentence. |
| A few words. | ⌘K finds a conversation by what was said in it. In the take the app itself was asked for "old links", letter by letter (`examples/film41.rt`), and had one row left. |
| Back to the very place. | Return opens the session again, at the line that was found, also when it had ended five days before. The take fails if the line isn't there. |
| Or turn back to it. | Looking back: the bar is turned to the time at which the line had just been said (`examples/film41_back.rt`). |
| battle | The name. |
| 0.4.1 | The version. **To be true on the day.** |
| Keep small delays small. | The app's first sentence. |
| brew install --cask midagedev/tap/battle | README. |

The film says no number for how fast it finds, compares with nothing, and does not say that the words in sessions of other machines are searched.

## What is the app's, and what is the film's

First act:
- Each session of the room is two pictures that the app drew: its row in the list, and what its terminal showed. In the app they are one list and one terminal at a time; that eight of them hang in a room is the film's.
- "Your turn 1m" to "9m", the yellow after ten minutes, and that ⌘J goes there are the app's. The clock of the take was put forward by a minute each time (`tidy::ahead`); in the film a minute lasts half a second. The take fails if any other row is yellow, or none.
- That the one that waits loses its light and color is the film's. The yellow row is the app's yellow. In the window the light goes from the row, which isn't yellow any more once one is there, to the line itself: that is the film's.

Second act:
- The field with its letters, the rows, the window and the pages are pictures that the app drew of itself, four or three dots a point. Nothing is painted over.
- The app shows what it finds as rows. Until the last letter the film shows the same finds as the conversations themselves: `talks.json` has what the app found after each letter
  (23 by a text at "ol", 16 at "old", 8 at "old li", 3 at "old lin", 1 at "old links"), and that is what lights up. Also "told" and "sold" have "old" in them, for the app as well.
  At "o" the app looks only at names, and in the film nothing lights up.
- The found line is lifted from its page and 1.55 times as large; the rest of its page is dimmed. The row is there in the app as soon as it finds. That it comes on the beat, a second after the last letter, is the film's.
- The light on the words lands in the row and at the place in the page, and is out within 0.4 s. What is left is the app's own: the row in gray with the found words in bold, and in the page the white mark on "old links".
- The third in that row is no picture but a page that the agent wrote (`front-page.html`, made up); in the row the app has drawn it itself, with Quick Look. As it flies it is the same page, drawn by `qlmanage`.
- The pictures are in ⌘K at once. That they fly there one after the other is the film's.

Third act:
- All that moves in the window is the app's: how it opens, the cards, the days and the bar, taken sixty times a second while the bar was turned by the way that `takes.sh` has. The film adds the camera, and nothing comes out of the window.
- The window was 1000 by 600 there, and is shown as large as the one of 1200 by 720 before it, so that the words can be read. A window of the app can have either size.
- The day and the time (Thursday, 2:44 PM) are the same at which ⌘K had found the line (Thu 14:44).
- At the end the light is on the card with the line. The app has no yellow there.

That the thread of the bar goes on to the room, the keys, the film's words and all that flies are the film's, and so is its yellow in the second and third act: it is only ever on that one line.

Looking back has only been seen on the Mac so far. The film doesn't say for which system it is; the command that it shows is the Mac's.
