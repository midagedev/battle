# battle with VoiceOver

What VoiceOver finds in battle. **Nobody has listened to it yet.** `tools/drive.sh voice OUT` makes up some sessions and asks for every
element of every window with the calls that VoiceOver makes itself (`AXUIElement…`, here of a process to itself, for which nothing has to
be allowed). It writes down what each is, is called and says, in English and Korean, as `OUT/voice-*.txt`, and fails if something that
can be pressed has no name or can't be found. The screen has to be unlocked, as macOS answers none of these calls while it is locked. How it sounds, in which order one comes by things and whether it is too much to hear
can only be told by somebody who works with it. Please say so in [issue 4](https://github.com/midagedev/battle/issues/4).

| Where | What is read | What isn't |
|---|---|---|
| The list | Each row is a button: name, state, since when, what it asks, branch, account. Pressing goes there, "Move Up" and "Move Down" are actions, the help has the folder and the shortcut | |
| The terminal | An area of text with the name of its session: the rows on screen, by line, word and character, the cursor and what is selected | New output isn't announced: an agent draws its rows again several times in a second. What is above the screen, until one scrolls there |
| A session that begins to wait | "checkout, Needs permission", once, while battle is in front, also when one types in another session. From three at once only how many. Elsewhere the notification of the Mac says it | That one has finished, on purpose: the row says so |
| New session (⌘N) | A page in the place of the terminal: fields, boxes and buttons with their names | |
| Find (⌘K) | The field; each row is a button, and the one that is chosen is said | |
| Back after a while | What you said and what is asked now, as one text | That it came up. It folds after 15 seconds |
| The card under the pointer | Not there on purpose: the help of the row says the same | |
| This Mac | Numbers, spikes and sessions, as texts and buttons. The graphs are buttons with the numbers of now | How a graph went. Texts say that they can be pressed, and nothing happens then |
| Past sessions, handed between agents | Tables and buttons | |
| A file on the phone | Its name is the title of a dialog, with *Source*, *End* and *Close*. A video or a sound has the browser's own player. The numbers of lines are left out, and lines are read as the text that they are. What can be opened there is in `docs/ref/phone-api.md` | Names of texts and code in the terminal have no link: under the three dots the terminal can be shown as text, where they do |
| Settings, with the tabs for accounts and phones | Tabs, fields and buttons with their names; of a phone its state, the address and the code | |
| Menus | All, with what waits behind the name of a session | |

## Where the keys lead

⌘1 to ⌘9, ⌘J, ⌘↑ and ⌘↓ go to sessions, ⌘K finds one, ⌘N starts one, ⌘W closes the one on screen (so does the action *Close* of a row), and the menus have the rest. Tab stays in the terminal, as its
program needs it, so it doesn't lead into the list: that is for the keys above or VoiceOver's own cursor.

## What is still open

- To hear it: the order of things in the window, how much a row says, and whether what is said aloud comes at a good moment.
- New output of the terminal. Reading only what the agent has said to the end would be of use, but tarae has to tell when that is.
- The strip that comes up after a while folds by itself, however far one has read.
