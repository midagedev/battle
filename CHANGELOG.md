# Changes

## 0.6.1 · 2026-12-31

- **The lead's row is a row like any other.** A press anywhere on it goes to the lead, and below its name stand its last words instead of a count of the work that it gave. Its agent, model and account are in the row's right-click menu and in the settings, and on the phone behind the lead's name. The arrow before a session that the lead gave work to is gone; the session's card says it in words.
- **The + beside a project opens the same page as <kbd>⌘N</kbd>**, with that project chosen: say what you want done, or press Return to begin without words. <kbd>⌥</kbd>-click, or *Start at Once* in its right-click menu, starts one without the page, as a click did before.
- **Focus takes the list away, too.** While <kbd>⇧⌘F</kbd> is on, the terminal has the whole window. One line above it says which session you are in and how many others wait; press that to end focus, and the list is back as it was.
- **The page for a new session shows more of the project without a press.** It has up to 40 of its conversations instead of 8, each with what you asked last, what came of it, and which agent and account that was. Below the button stand the branch, what isn't committed, the worktrees and the last commits, and the card of a project in the list says the same.
- **The page for a new session always says whose account it uses**, also while an agent has only one, with how much of its limits is used and when they begin anew. The end of that menu goes to where you add another.
- **The terminal for a moment stands below the session instead of over it.** <kbd>⌘T</kbd> leaves the last lines of the agent in sight while you type a command. Each has its own keys, wheel and past, and the edge between them can be dragged. With the conversation open there are three. The session keeps its size, so its program draws nothing again.
- **A command that the agent asks you to run is one press away.** Agents write it as `! command`; click it in the conversation or in the terminal, and it runs in the terminal below, in the folder of the session. With <kbd>⌥</kbd> it stands on the agent's own line instead, and you press Return. One with something to fill in, such as `<name>`, only stands there. Nothing runs by itself.
- **The agent hears how that command ended.** When it is over, the line above it says so, such as "Succeeded in 12 s", and the session that asked gets a letter with the command, its exit code and the time, so you don't have to go back and say that you did it. What the command wrote is not sent, as a login may show a token. *Don't tell* is beside it while it runs, and `terminal.tells` turns it off for good. <kbd>Return</kbd> goes on in a shell below what it wrote. This is for agents that take battle's letters through their hooks.
- **The keys that show while <kbd>⌘</kbd> is held look like keys**, with an edge around each. The lead's row has its <kbd>⇧⌘L</kbd> there as well, and a last line says that <kbd>⇧</kbd> brings more.
- **⌘N is never held up.** With as many sessions open as you allow, battle now asks when you press *Start*, below the button, instead of with an alert before the page opens. What you wrote stays whatever you answer, and the question goes away by itself once there is room.
- **Past sessions are a page in the place of the terminal**, like the settings and a new session, and no longer a window over the list. <kbd>⇧⌘T</kbd> opens and closes it. What was cut off is at the top and one press opens all of it again; below is what you closed, the last first. The chosen one says what opening it would do. To find one by its words there is <kbd>⌘K</kbd>.
- **What you come back to says what was committed, also with the conversation open**: one line at the bottom, such as "2 commits in web", with *View changes*.
- **Less to choose from.** The line below the list about folders to tidy up is gone, and so are the window of what agents gave each other and *End* beside *Close* in a session's menu. Folders that can go are in the window that opens from the numbers of the Mac, which leaves alone a worktree that you kept when you closed its session; what agents gave each other is in `battle task`.
- **The same words for the same thing.** The *Look* tab of the settings has the terminal, the conversation, the list and the language apart, the phone closes a session that has ended with *Close*, as the Mac does, and it counts the sessions of all your machines before it asks whether you want one more. A device that wants to come in is told of with your other machines, where you have any.

### Fixed

- A session that starts in a new worktree stood in the list twice for a moment.
- With the page for a new session open, a change of the language left the name of the login in the old one.
- With `screen.motion` off the terminal of <kbd>⌘T</kbd> still slid.
- After you gave *Move session* another shortcut, <kbd>⌥⇧⌘↑</kbd> and <kbd>⌥⇧⌘↓</kbd> still moved one.
- Pressing <kbd>⌘N</kbd> while the page for a new session was open could lose the letters typed right before.
- A machine for which you had written down where its battle is was said to have none when it was checked.
- With the phone on its side, the buttons below the list were cut off, and there was no way to close a session or to change what the lead runs on. Both are behind the ⋯ at the top now.
- On the phone, when letters began several turns of a conversation, only the last of them kept its line with the time and the work done.
- **A session keeps its name when its conversation is branched.** Claude Code calls a branch by the first words that it finds in it, such as "Another Claude session sent a message: …", and battle took that for a name that you gave. Now it keeps yours and gives it back to Claude Code; a session without a name has that of the conversation it was branched from. Sessions that were called so before get theirs back with your next message.

## 0.6.0 · 2026-12-31

Sessions on your other machines work like those here, and a new session begins with what you want done.

### Your other machines

battle there has to be this version, too.

- **A session of another machine tells as much as one of this Mac.** Its last words and what it asks you are in the list, on its card and on your phone, it calls you when its turn has been over for a while, and its limit, its bars and how long it has been still are there, too.
- **The conversation of a session on another machine opens like one of this Mac**, with <kbd>⇧⌘C</kbd> and on your phone: its pictures, what is further up, <kbd>⌘F</kbd> and the agents it handed work to. That machine reads its own record and sends only the part you look at; none of the record is copied to this Mac. Its files can't be opened from here yet.
- **A session on another machine can be opened again from here**, as one of this Mac: where it ended or was closed, on your phone, in *Past Sessions* and <kbd>⌘K</kbd>, and on the new session's page. That machine does it, with its own login and settings; nothing of the conversation is copied. *Past Sessions* has those of all your machines in one list, and says which one it can't reach. A Windows PC can't do this yet.
- **Pictures and files go into sessions of your other machines, too.** Paste or drop them as you do here: battle brings them to that machine, and their path goes into the session that you gave them to, also when you are in another one by then. The title says how far it is, and <kbd>⌘.</kbd> stops it. A file can have 32 MB. Pictures from your phone go the same way.
- **The lead of another machine stands with the lead**, as "Lead · desk" at the top of the list and on your phone, and no longer as a session of a project called "lead". While this Mac has none, <kbd>⇧⌘L</kbd> goes there.
- **The sessions of a Linux server stand in the list, too (beta).** Connect to it under *Settings, Machines*: if battle isn't there yet, one press puts it into `~/.local/bin` over your own `ssh`, without root. That machine downloads it from this release, and it is kept only if its hash is the one that your app knows; without internet there, you choose the downloaded file. A newer one goes there the same way, and it can be taken off again. For x86-64 with AVX2, and for ARM64 with glibc 2.34 or newer.
- **Tell the lead "add my Tailscale machines".** It looks at each one without changing anything, and one card asks you, on the Mac and on your phone, with a switch for each machine. You press once; battle does the rest and the lead tells you what came of it. Where only you can go on, such as signing in, a terminal opens with the command typed, and you press Return. For agents and for you, it is `battle machine`.

### A new session

- **A new session begins with what you want done.** <kbd>⌘N</kbd> opens a page in the place of the terminal instead of a window over it: choose the project, write the request, press Return. The list beside it stays alive, so you can go and answer a session; your words wait on the page, and a dot beside the + says so. What went on in the project stands at the right, one press away. If the session can't be started, your words are there again, with the reason.
- **The + beside a project opens a session at once.** It takes the agent that you used there last, with the same account, worktree and access that a new session would have offered, and you can type right away. A strip below says what it was opened with, and *Change…* is there until your first word. Close it without a word, and nothing is left of it: no question, no worktree, no branch, no past session. Right-click the +, or hold ⌥, to choose first.
- **The new session's list says what each project is about.** Below the name and the path stands what you asked for there last. Of a repository in which you never started anything, it is the first words of its README, or its branch and last commit. It is the same on your phone.
- **Go on with a conversation from the new session, too.** The project that you choose shows its branch, its worktrees and its last conversations. Return on one opens it again, or goes to it if it is open.
- **A new project needs only a name.** Write one that nothing has yet, and battle says where it will make the folder. Return once more makes it, with an empty git repository, and starts your agent there. From your phone, too. What is there already is opened as it is.
- **<kbd>⌘K</kbd> ends with *New session*.** What you looked for and didn't find goes to the new session's page as your request. It is never chosen by itself.
- **The first time, battle opens on a real new session.** The four pages with practice sessions are gone. Write what you want done, choose whether agents ask first or have full access, and start; below are the project's last conversations, the agents on this Mac, your other machines, your phone and the colors. If you choose nothing, agents ask.
- **What you write on your phone for a new session goes along with its start**, as when you type it behind the agent's name in a terminal. battle no longer pastes it and presses Return, so a question about trusting the folder or signing in stays yours, and your words come after your answer. If the session ends before that, they are in the field on your phone again.
- **"Other" beside the programs is called "Command" now**, and the shell says that no agent is in it.

### Coming back, closing, and the rest

- **Coming back to a session shows what the agent left for you to decide.** What it asked at the end of its answer stands word for word under the terminal, where the first paragraph was, and in the list, in ⌘K and on your phone. If your last words were only "yes", those before them are there too.
- **Coming back to a session shows where it has committed, too**, such as "2 commits in web · 1 commit in api": those that it made since your last words and that are still there, also in other folders than the one it began in. *View changes* beside it shows them in the terminal for a moment. Where battle can't be sure, it says nothing. For Claude Code, and in `battle back`.
- **Closing and opening a session on the phone keeps you waiting for nothing.** Close it and you are in the list at once; its row says that it is closing until it is over, and a line then says what is left of it, with a way to open it again. You are asked first only if it is at work, waits for you, or can't be opened again. A new one shows its program the moment it draws. Until then you read what you asked for, where, and the very commands that battle runs for it, with what they say and how long each takes; never a key, nor anything of the environment. The three bars look out from behind the keys meanwhile, and slip back there without keeping you.
- **The Mac shows what it runs while a session opens**, and only if that takes a moment: the commands as they are, what git says, how long each takes, and the three bars looking out from below. That is gone the moment the program draws, and if it fails you have the commands above the reason. Where a session was closed you see what you asked for last, and whether its worktree is still there.
- **Looking back answers the pointer.** What you can press has a hand and lights up, also the darker cards beside the middle. Rest on a card and it says whose words these are, when they were said and what a press does; the one at your hand has buttons to go to the talk, see it larger or open what came with it. A cut mark on the bar shows all of its words, and a link its whole address.
- **After an update the part of battle that runs without its window becomes the new one, too, while your sessions run on.** Until now it stayed the old one until no session was open, and fixes to letters and to what can be opened again didn't arrive. battle waits for a quiet moment, and what you type meanwhile isn't lost. Of a session with a lot of output the oldest lines above the screen can be; the agent's own record keeps the conversation.
- **On Windows, <kbd>Ctrl+Shift+K</kbd> finds a session, as <kbd>⌘K</kbd> does on the Mac**: by its name, its repository or its branch, and by what was said in Claude Code and pi. The conversations that you close from now on are found too, and <kbd>Return</kbd> goes on with them. A slip or the other keyboard is no trouble.

### Fixed

- **Pressing *Copy* beside code in the conversation ended battle.** The code was copied and your sessions ran on, but the window was gone.
- **A link to a file, pressed in a session of another machine, opened the file of that path on this Mac.** battle says now that the file is on the other machine, and the same of an address such as `http://localhost:3000`.
- **Opening a picture from the conversation made one more copy of it at each press**, once the file that battle had made for it was cleaned away. The new file is found again now.
- **In the dark look the cards of files and artifacts were read again whenever the window became a little wider.**
- **That a picture isn't in the record any more was said in English**, whatever language battle speaks.
- **On your phone the question before a session is closed could go away while you read it,** when the line to the Mac was gone for a moment. It stays now, and can be answered once the line is back.
- **On your phone a session of another machine could stay without its terminal once that machine was back**, with words in its place and a button to try again. The time that the machine is away isn't counted any more.
- **After a Korean name, a new session took two presses of Return.** The first one only ended the last syllable. One is enough now, also after a folder, a branch or a command, and Esc and the buttons work the same way. In Japanese and Chinese the Return that takes the word on offer still leaves the window open.
- **A conversation that you renamed with `/rename` kept its old name in the sidebar until your next message.** The new one is there at once.
- **In some languages words were cut or lay over each other in narrow places.** Every place is measured in all nine now.
- **After you had a folder removed in the window *This Mac*, now and then nothing said that it was gone.**

## 0.5.1 · 2026-12-30

- **The Mac's new session finds the projects beside yours, too.** Write a part of the name, and a repository in which you never started anything is there, as on the phone. Without a word the list is what it was: the folders you used last.
- **Fixed: now and then a new session never came.** macOS sometimes didn't tell the process that keeps a session that all of its instructions had arrived, and it waited for the rest forever. It doesn't wait for that any more.
- **Fixed: when you stopped looking back, the card at your hand could go away and come back**, or others went by over it. What you stop at is there at once and stays, and at any speed there is a card in the middle and each session has its name once.
- **Fixed: on your phone the names of the keys behind ⋯ ran over the edge of their buttons** in German, French, Spanish, Portuguese and Japanese. They go on in a second line now, and with the phone on its side they are in one row, which leaves more of the terminal.

## 0.5.0 · 2026-12-30

battle in nine languages, and a phone that finds every project. This is about the Mac and the phone. Of it, the beta for Windows has the languages.

- **battle speaks nine languages**: English, 한국어, 日本語, 简体中文, 繁體中文, Deutsch, Français, Español and Português (Brasil), on the Mac, on Windows and on your phone. It goes by the language of your system, and the settings have the others. Dates, numbers, quotation marks and dictation are as each language has them, and Chinese characters have the shapes of the language that they are in. No native speaker has read all of it yet: if something sounds wrong, [tell us](https://github.com/midagedev/battle/issues/new?template=words.yml).
- **A new session from your phone can go to any of your projects**, also to one whose sessions are all closed. Those that you used last are there to press, and *Project* opens a page with all of them, the last ones first, and a field to find one: with a slip, by a shortened name, or written with the keyboard in the other language. Below them are the other repositories in the same folders, which battle has never opened. Worktrees are left out.
- **Your phone loads less.** What was said and the list go to it compressed, and the page is only loaded again if it has changed.
- **Looking back shows at a glance who said what**: what you said is to the right and what the agent said to the left, as in the conversation, also for the cards further back.
- **The words at your hand stay in the middle while you look back**, always as wide, and the other sessions stand beside them. When another session has its turn, its card comes to the middle from the side. What was said before and after is in larger letters, with one more above in a high window.
- **While a session is on its way, the three of battle's icon keep you company** if it takes more than a moment. They make way as soon as the program shows anything, the one in the middle nods at each letter that goes to the new session, and when it takes long or fails they say so.
- **A session that is over says so in one place, with what you can do.** One that has ended keeps its screen, with a strip below it. One that you closed, on your phone for example, can be opened again right there, also with <kbd>Return</kbd>, and it says beforehand whether the conversation goes on. If it can't be opened again, it says why.

### Fixed

- **A phone that had lost its network for a while could miss a notification.** battle counted it as looking, and told it nothing. It is told once it has been silent for 35 seconds, of what still waits.
- **A session that wrote a great deal stopped on your phone**, after about 76 MB, until it was opened again.
- **Changing what the lead runs on from your phone** could leave the Mac at the old one, with *This session is closed*, while the new one ran. battle goes along with the new lead now.
- **A `settings.txt` that is a link to a file elsewhere**, as with dotfiles, could go unwatched from the moment the link was made, so that changes there weren't taken over until battle was started again.
- ***Opening the session…* stayed over the terminal** after a session couldn't be started, or when the new one had the name of the one before it.
- **A new session was sometimes not written down**, if battle looked in the moment in which it was being started. Until another one was opened or closed it was missing from what can be brought back after a crash, and once closed it wasn't among the past sessions. battle looks again now until it knows the new one.
- **The conversation that a session had changed to**, with `/clear` or `/resume`, wasn't noted if that couldn't be written just then, as on a full disk. After a crash the one before came back. battle tries again now until it is written.
- **Pressing an old notification** could lead to another session, if its own had been closed and a new one had its number since. Such a press only brings battle to the front now, and so does one on a notification of a version before this one.
- **The line about folders that nothing needs could stop answering** until battle was opened again, if much in such a folder couldn't be read or its disk didn't answer. Measuring takes half a minute at most now, and a folder whose size isn't known by then is named without it.

## 0.4.2 · 2026-12-29

Finding, by the same rules everywhere, and links that open. This is about the Mac and the phone. Of it, the beta for Windows has only that links to the web stay links after battle is opened again.

- **Find something while you look back.** Press <kbd>⌘Y</kbd> and write: the time folds together until only the places that have it stand beside each other, each with its day. <kbd>←</kbd> and <kbd>→</kbd> go from one to the next, <kbd>↑</kbd> and <kbd>↓</kbd> through what was said around it, and Return goes there. The same rules as in ⌘K, and what you wrote in ⌘K comes along.
- **Looking back shows what was said before and after**, not only the words at your hand, whenever the hand is slow or rests, and also while nothing is looked for.
- **Looking back shows the links, files and documents that were given**, documents as they look, and finds them by their name or their address.
- **⌘K finds what you meant**: with a slip, with other spaces, or written while the keyboard was set to the other language, and by shortened names such as `btl`. What is there as you wrote it still comes first, and faster than before. `"In quotes"` is meant to the letter, and `-word` leaves out what has that word.
- **A picture, link or file in ⌘K leads to the conversation in which it was given**, as every other row does. <kbd>⌘Return</kbd>, or a click with <kbd>⌘</kbd>, opens it. Until now it was the other way round.
- **Find in a conversation with <kbd>⌘F</kbd>**, on the Mac and on your phone, by the same rules as ⌘K. Every place in sight is marked, and above the field are the pictures, documents and links of the conversation: one press leads to where it was given. In long conversations it is many times faster.
- **Coming from ⌘K, the very picture or link has an edge**, and the conversation comes up if it was turned off.
- **A name of a file is a link also when its folder was only said before it**, as in "in `~/Movies/one/` are `a.m4a` and `b.m4a`": in the terminal, in the conversation and on your phone. In the conversation, files outside of the session's folder can be pressed too, and folders.
- **When Claude Code links to a file by a name, as "the plan" for `docs/plan.md`, that is a link in the terminal.** Claude Code only marked them for terminals that it knows by name; now battle tells it. In sessions that are opened from now on.
- **Links that a program marked are still links after battle is opened again** or connects to a session anew. Until now only their words came back.
- **Looking back can be felt on the trackpad.** What macOS plays for apps was too weak to notice; battle now uses a stronger one of the trackpad's own.

## 0.4.1 · 2026-12-29

This is about the Mac and the phone. Of it, the beta for Windows has the turns, with <kbd>Ctrl+Shift+J</kbd>, the name in `TERM_PROGRAM`, and the repair of terminals that looked damaged.

- **Look back** with <kbd>⌘Y</kbd>: what you and your agents said to each other in all sessions of this Mac, by its time, as far back as 30 days. Turn the bar with the trackpad, the pointer or the arrows; slowly it goes word by word, fast it has one card for each piece of work. <kbd>⌘−</kbd> and <kbd>⌘+</kbd> have more or less of the time on it, space shows a picture alone or all of a long answer, and Return goes to where it was said, also in a conversation that has ended. It reads the agents' own records while it is open, and writes nothing down.
- **A session that has finished stays your turn until you tell it what is next, or close it.** Its row says *Your turn 25m*, also after you have looked at it. If one that you spoke to today has waited for more than ten minutes, and nothing asks or has failed, the one that has waited longest turns yellow, once. <kbd>⌘J</kbd> goes through all of them, the longest wait first, and closing one brings the next. While something it began still runs, it says *background 12m* instead, and it isn't your turn for up to 45 minutes; what ran before you last spoke doesn't count, nor does a server, which battle knows by the port that it listens at. Not all turn yellow: not sessions that run anything but servers, have set a time to go on by themselves, have had a letter from another agent since you last spoke, or belong to an agent, such as Codex, that doesn't say when you last spoke. Your phone's first screen has the same.
- **See what an agent made for you without opening it.** Web pages, Markdown, PDFs, recordings and drawings that it made or sent are below its answer in the conversation, as they look, on the Mac and on your phone. Rest the pointer on the name of one, in the terminal too, for a larger look, with the pages of a PDF and the length of a recording. ⌘K has them among the pictures. macOS draws them on this Mac, and nothing is fetched from the network for it.
- **An artifact that Claude published is there with its picture and its title**, below the answer, in ⌘K and on your phone. A press opens it in your browser. The picture is of the page as it was when it was published, made on this Mac: battle doesn't ask claude.ai for anything. In sessions from before this version, those whose file is gone have only their title.
- **Claude Code shows the pictures that it reads in the conversation itself**, in the terminal, also on your phone. This is for sessions that you start from now on, with Claude Code 2.1.353 or later. Set `CLAUDE_CODE_IMAGE_THUMBNAILS=0` to turn it off.
- **Pictures in pi, and in Neovim with snacks.nvim**, without setting anything up, and links in pi. What you have set for them yourself stays.
- **The name of a picture in a terminal is a link.** Rest the pointer on it to see the picture, and click to open it. Recordings, PDFs and web pages can be seen and opened in the same way; other files still with <kbd>⌘</kbd>, which now shows a line below their names.
- **⌘K finds what was said, also in conversations that have ended.** Write a few words of it: below the sessions that match by name come those in which you or the agent said it, with the words around it. Return goes there, starts the conversation again if it had ended, and leads to that very place. It reads the agents' own records on this Mac, only while you look, and writes nothing down.
- **Pictures, links and files are at the bottom of ⌘K**: the last ones of all conversations, or once you write something, those that go with it. <kbd>Return</kbd> opens one, <kbd>⌘Return</kbd> goes to where it was said.
- **The rows of ⌘K have what was said last**, as the list beside the terminal does.
- **A past session without a name has what you asked for in its place**, in ⌘K and in *Past Sessions*.
- **The conversation can stand at the left or the right of the terminal**, and not only above it: *View, Place of the Conversation*, or *Settings, Appearance*. Drag the edge between the two, or press it twice for halves. A window that is too narrow for both has it above.
- **The paragraph under the pointer has a faint ground** in the conversation, so the eye finds its line again.
- **Pictures that an agent sent you stay**, also when it has removed the file or written the next one over it. battle keeps up to 256 MB of them, on this Mac.
- **Pictures in the conversation, in ⌘K and on your phone are there at once when you see them again.** battle keeps small ones of them in `~/Library/Caches/battle`, 50 MB at most. When a conversation or a file is gone, its small pictures go too, and you can empty the folder at any time.
- **A session has an address**, `battle://session/62`, or `battle://session/desk/3` for one of your machine *desk*. Open it from a note, an issue or a web page, and battle comes to the front with that session. It only chooses what you see: nothing is typed, started or ended by it. Not on Windows yet.
- **A click on a notification brings the window back** also when it is in the Dock.
- **Programs in a session are told that they are in battle**: `TERM_PROGRAM` is `battle`, with its version in `TERM_PROGRAM_VERSION`. Until now it was `tarae`, the part of battle that keeps the sessions, without a version. This is for sessions that you start from now on.

### Fixed

- **A terminal could look damaged after you went to and fro between sessions**, with rests of older text between the new, until you changed the size of the window. It happened when a session changed its size while its agent wrote: most often when you came back to one that a phone had just had at its own width, or that has its conversation beside it.
- A picture in a terminal kept its old size after the letters became larger or smaller, until the program wrote something.

## 0.4.0 · 2026-12-27

- **The sessions of your other machines are in the same list**, on the Mac and on your phone. *Settings, Machines*: press *Connect* beside a machine that this Mac knows, from your ssh configuration or from Tailscale, or write the address, and battle tries it at once; if something is in the way it says what, and what to do. Then you read them, type into them and start new ones there as if they were here. They live on that machine: when the line is cut they go on, and come back by themselves. It takes battle on both sides, and you sign in to your agents on each machine yourself. Letters between machines, and opening files of the other one, aren't there yet.

- **With several machines it stays clear whose subscription a session uses.** An account that is signed in on two of them is one line in *Settings, Accounts*, with where: *This Mac · desk*, and its limits are the newest that any of them has seen. Where nobody is signed in, *Sign in on desk…* opens the terminal there. A provider is shown under the machine that it is written down on, and can be written to another one with the name of its key's variable and never the key. A new session offers the accounts and providers of the machine that you chose, by their names, also on your phone.

- **The line with CPU, memory and disk is about the machine of the session on screen**, and a press shows all of them. One that you aren't looking at speaks up only when its memory or disk runs out.

- **What you type into a session of another machine is on the screen at once**, also when that machine is far away. battle first sees that the program writes what you type, so a password never shows, and it takes back at once what the program did not write. It does this only on a line that takes 30 ms or more; *Settings, Shortcuts* turns it off. And another session there that prints without end no longer holds up your keys, and Ctrl-C is seen at once.

- **One lead for all your machines.** Turn it on for a machine in *Settings, Machines*, and say "do this on desk": the lead starts a session there, with that machine's folders and accounts, and tells you which. Its letters, its end and what it is stuck on come back to this Mac. What happens while the line is cut, or your Mac sleeps, comes once when it is back. An agent there can write only to the sessions here that wrote to it. `battle fetch desk/3` brings its committed branch into your repository as `desk/BRANCH` and touches nothing else. No agent can turn this on.

- **Speak a request on your phone, and send it without a hand.** One press on the microphone and what you say is written into the session as you say it. After a pause *send it* sends it, *scratch that* takes the last words back, and *stop listening* ends it; the words are yours to choose in *Settings, Phone*. Your Mac does the listening itself: nothing goes to a server, and no sound is kept. macOS asks once whether battle may.

- **pi, OpenCode and tongs work as Claude Code and Codex do.** The list knows whether one works, asks or is done, letters of the other sessions arrive between two steps, its conversation can be read above the terminal and on your phone, and one that was cut off goes on where it was. tongs asks for permission with *y*, *a* and *n*, and your phone has a button for each. OpenCode needs version 2.

- **Choose whose models a new session uses.** *Settings, Providers* has the servers that you write down once: Ollama, bloomery or vLLM at home, OpenRouter, or any other that speaks as they do. A new session with pi, OpenCode or tongs offers them with their models, also on your phone, and remembers what you took for each folder. battle keeps the name of the variable that has the key, never the key. `battle provider` does the same in a terminal.

- **A new session offers the agents that you use**, the last three side by side and the others under *More*, and one that isn't there yet is installed in a terminal: battle writes its makers' command, and you press Return.

- **A session that was cut off says who did it, and opens again from where you read that**: a button above its terminal, and one in the session on your phone. Its conversation goes on, and what you were writing on the phone goes along.

- **In the browser of a computer you type into the terminal**, as in the app: open a session and write. Pictures can be pasted or dropped anywhere on it, and one that is still on its way goes along when you press Return. A picture can also be sent alone.

- **Speak of what you look at.** A picture, a video or a file that is open has *Copy path* and *Talk about it*, which puts it into what you write to the session.

- **battle for Windows, as a beta**: from the [Microsoft Store](https://apps.microsoft.com/detail/9PHC78HS7F56), or unzip `battle-windows-x64.zip` and open `battle.exe`. It has the list with one yellow row, real terminals that go on when the window is closed, letters between sessions, worktrees and the lead, with Claude Code, Codex, agy, OpenCode and pi. It needs Windows 11 on an x64 PC, and as the one in the zip isn't signed, Windows may hold that back the first time: [what to click](https://github.com/midagedev/battle/blob/main/docs/INSTALL.md#on-windows). A Mac can have the sessions of such a PC in its list; the other way round isn't there yet, nor are the phone, several accounts and the conversation above the terminal.

- **Connect another phone or computer while you are away from the Mac**: `battle phone pair` in a terminal gives the address and a code, and a phone that is connected already asks whether to let the new one in.

### Fixed

- On your phone, a text that had arrived could stay in the field as if it hadn't, when the Mac was busy or the phone was put away. battle looks for it in the session now, and clears the field once it is there.
- On your phone, a request that was sent while its picture was still on its way went without the picture.
- While the first Korean, Japanese or Chinese letter of a request was being composed, the hint in the field of an agent, such as *Try "fix the tests"*, stayed behind it. It goes with the first stroke now.
- A new device whose page was loaded again while it waited for the yes was asked for a code once more, though it had been allowed, and stayed in the list as one that nobody used.
- When an app that an agent had started ended, such as a test that opens a window, macOS could end other sessions with it. Each new session now stands apart from the others. Sessions that were open before the update still share, until you open them again.
- A picture that you had given to Codex, agy or Grok could be removed after a week though its conversation could still go on, where battle can't read the record of it. It stays now for as long as the session is among the past ones.
- On your phone, a text that you had not sent to a session could show up in another one that got the same number after you closed the first.
- On your phone, the first text of a new session was lost when it didn't go in and something was in the field already. It stands below that now.
- A session that macOS ended was shown as *Ended*, as if it had been closed, and not as *Cut off*.
- A command that you wrote for a new session was remembered whole, with a key if there was one in it. Only the program is kept now, and what an older battle wrote is cleared.
- In the list on a wide phone or a tablet, *New session* and *Terminal* reached over its right edge.
- When the session on screen was closed from elsewhere, such as by an agent or on your phone, another one took its place, and what you were typing went on in that one. Now its last screen stays and says that it is closed, and nothing is typed anywhere until you go to another.
- A session that closed one that it had started was told afterwards that it had ended.
- When the daemon was replaced while you typed, battle meant to say that some of it may be lost, and didn't.
- A new session that took a while to open came on screen although you had gone to another one meanwhile. Now it is only in the list then.
- A command such as `battle skill | head` ended as if it had crashed, and macOS wrote a report of it.

## 0.3.5 · 2026-12-26

- **The row of keys on your phone has what you need just then.** While you type into the terminal: a picture and *Paste* side by side, and all four arrows, as the keyboard has an Enter of its own and no arrows. Without the keyboard: a picture, the pen and Enter. At a question: Tab, left and right. What battle does is at the left, and the keys of a keyboard are at the right.
- **What you paste there goes to the agent as one paste**, also many lines, and nothing is sent until you press Enter.
- **Closing a session on your phone says goodbye.** What was there steps back, the three bars of the icon drop in while its program ends, and they sit down once it has; until now the screen changed piece by piece and then jumped. A press skips it. They are also there while a new session starts, and going between the list and a session is a short move and no longer a cut. If your phone is set to reduce motion, all of it stands still, and at the end of the list you can turn it on for battle alone.
- **In the list on your phone the last bar of a session at work goes up and down a little.** It stands still when nothing has happened for eleven minutes.
- **Files that Claude Code sends you are in the conversation**, on your phone and on your Mac: a song, a page or a text is one press away, and a picture is there itself.

### Fixed

- A file named in the terminal or the conversation wasn't found when the agent had gone into another folder than the one its session began in.

## 0.3.4 · 2026-12-25

- **The list on your phone says in words what works and what has stopped**: *Working 12m* or *3m ago*, and those that work have a part of their own. Until now it was the same figure for both, in another shade. Under the name of one that works is what it is at, such
  as *Run the tests* or *Editing upload.ts*, and at its right the bars of the last sixteen minutes, as on your Mac. If nothing has moved for eleven minutes, it says so.
- **What you can press in that list looks like it**: the rows of each part stand on a face of their own.
- **On your phone you type into the terminal itself**: press the pen, or next to the cursor. A Korean syllable is at the cursor while you make it, `/` and `@` open their lists, and there is no field in between. Put
  the keyboard away to end it. The terminal goes up together with the keyboard. For a longer text there is *Write several lines*
  behind the dots, and beside it you choose which of the two the pen opens: on a slow connection the field is quicker. In the conversation, you write in the field as before.
- **A picture that you add from the row of keys goes to the agent as on your Mac**, as a paste and not as letters.
- **After you add a picture you are still where you typed.** iOS puts its keyboard away to ask which picture; press anywhere, and it is back.
- Fixed: the top of the app on an iPhone's Home Screen, with the name of the session, was blurred by iOS 26.

## 0.3.3 · 2026-12-25

- **Your phone opens with what calls you.** The question that waits longest is a card, and you answer it there; if it is too long to be seen whole on the card, you open it first. Below it are the others that wait, new
  answers with their last words, and what you used last. The lead, while it runs, stays at the bottom, above the buttons. On a tablet the list is as it was.
- **Letters between sessions are in the conversation**, on your Mac and on your phone: from whom or to whom, and what they say. A turn that a letter began stands under it. On your phone, press its head to go
  to the other session.
- **The list on your phone says what the one on your Mac says**: the last words of each session, also once you have seen them, and for one that works what you told it. And a session
  is folded away as *Resting* only after a day without anything, not as soon as its turn is over.
- **A picture you add on your phone is a picture.** It stands above the field where you write, to be looked at or taken out, and no path is in your text. In the conversation, on the phone and in the window, what you sent is
  shown as the picture instead of its path, also in what you sent before.
- Fixed: a permission that counts down (*Claude Code will automatically block this request in 1:49*) often couldn't be answered from your phone, as the screen was another one with each second. Now it is answered at
  once. A question that differs in anything but its clock still isn't.
- Fixed: the field where you write on an iPhone could be left under the keyboard, if iOS told the page late, or not at all, how much its keyboard covers. Now either is enough: that iOS moves
  the page, or that it says how high the keyboard is.

## 0.3.2 · 2026-12-25

- **Choose what the terminal does while you read back.** It stays below the conversation, or it goes down with it and leaves the conversation all of the room, until you are
  back at the end, write, or the agent asks something. Until now the first was the way of the Mac and the second that of the phone, and that is how each starts. On your Mac it is in the View menu and
  in the settings (`chat.terminal`), on your phone behind the *⋯* beside the keys.
- **A Markdown file on your phone is drawn**: headings, lists, tables, the pictures beside it, and links to other files, from which the way back leads to where you were.
  *Source* shows it as it is written.
- **Diagrams in Mermaid are drawn too**, in files and in the conversation. battle doesn't bring what draws them: at your first press on *Draw* the phone loads it from
  cdn.jsdelivr.net, about 1 MB, and keeps it. It runs shut off from battle and from the network, so a diagram never leaves your phone. Press one to make it large.
- Code in the conversation on your phone has its colours.
- **From one picture or file to the next on your phone**: those that were named together have *‹ 2 / 5 ›* below. And a picture has *Save*, as a video does: all of it, also
  when a smaller one is shown.
- **Pictures in a conversation are large, and none is cut**: on your phone as wide as the words and up to half as high as the screen, two in a row if there are several. On your Mac
  they are larger too. And the conversation has a ground of its own, a small step from that of the terminal.
- **A session that something else on your Mac ended says so.** *Cut off* in the list and a notice, also if it was at rest, and *Open Again* in the menu of its row goes on with the
  same conversation. Until now it looked like one that you had ended, and was offered again only at the next start of battle.
- **Tell us what is wrong or missing**: the new Help menu has the GitHub forms for a problem and for a wish, an email and @midagedev on X. battle only opens the page or your mail app, with its version filled in.
- Claude Code is told to end only what it started, as a `pkill -f` of one agent can end the others.

## 0.3.1 · 2026-12-25

- **Save a video or a sound to your phone**: *Save* above it. On an iPhone it opens the sheet that has *Save Video*, for Photos; elsewhere, and for more than
  200 MB, the browser downloads it.

## 0.3.0 · 2026-12-25

- **A session on your phone is a conversation**: what you said and what the agent answered, from the record that the agent keeps on your Mac, and
  the lower half is its terminal, with the same keys as ever. Scroll up for the whole of a long session, and there a line has the way to your request before that, and to the end.
  What you write goes to the terminal as before, a question of the agent brings its terminal and the buttons, and *Terminal* at the top is one press away.
  For Claude Code, Codex and Antigravity.
- **The conversation has its pictures and files**: what you sent and what the agent looked at, small and one press from large, also when the file is gone by now. A
  name is underlined only if there is such a file, and opens it at its line. Code has a button to copy it.
- **The conversation is on your Mac too**: ⇧⌘C, or *Conversation Above the Terminal* in the View menu. Above is what you both said, with its tables, code, pictures and
  files, a button to copy code, and below the terminal itself, where you go on writing. Each scrolls by itself, and the agent doesn't draw anew. The key can be changed in the settings.
- **Drag the edge between the conversation and the terminal**, on the Mac and on the phone. It stays where you put it, and two clicks make halves again.
- **Each answer says what it took**: the time, the tokens that the model wrote, commands, edits and agents. Press the edits for the files, or an agent for its own conversation.
  Of earlier requests only the answer is there, and the texts on the way to it are one press away.
- **Find something in a conversation**, however long ago it was said: ⌘F on the Mac, and *Find* on your phone after scrolling up.
- The app is 8.3 MB on disk, for all of this 0.3 more.
- Fixed: on an iPhone the source of a page with a very long line stopped the browser.
- Fixed: a session that a phone shows at its own width went back to the Mac's when only the mouse moved there.
- Fixed: the key that detaches `battle attach` did nothing while Caps Lock or Num Lock was on.

## 0.2.1 · 2026-12-24

- **⌘-click a file's name, and it opens in its app**: now pictures, video, sound, PDF, web pages and documents too, which were only shown in the
  Finder before. What could run, such as a script, still is. If there is no such file on this Mac, battle says so.
- **Your phone opens more than pictures.** Press the name of a file in the terminal: a video or a sound plays, and a log, a text or source code opens at the line that came
  with its name, however large the file is, with its end one press away. A web page is drawn, with its source beside it. It can't reach battle or your sessions, and what it needs has
  to be in it or beside it. On an iPhone its scripts could send what is in the page itself to the internet: Safari has no way to prevent that. Files that often hold keys or passwords, such as `.env`, stay closed.
- **Sending from your phone covers nothing any more.** The pen that you write with is a tick for a moment, once your text was seen to
  arrive. If it didn't, or nobody knows, you still get words.
- **Several fonts for the terminal**, in the order that you want: a Latin one, then one for Hangul, then one for symbols. Each letter is drawn by the
  first font that has it, and what none of them has by the one that the Mac picks. In the settings, *Add fallback font…* is below the font, and arrows
  change the order; in the file it is `font.name = Menlo, D2Coding, Symbols Nerd Font`. A font that is gone from the Mac is said at its
  place, and the others go on. `font.korean` of before still works and looks the same. It is shown in the list, and the next change there
  makes it a part of it.
- **Go on with another account**: right-click a Claude session and pick the account. The same conversation opens with it in the same row, with
  its folder, worktree, name and model, and waits for you. battle asks first if the session is at work or waits for your answer. If the other
  account can't open it, the session is back with the one it had, and says why. The lead has it too, and keeps its role. Only you can do this:
  battle never changes an account by itself, and agents can't.
- **The lead's account in the settings** can be had at once: *Go on with this account now* stands below it while the lead runs with another.
- **Closing the lead** says that its notes stay, and which key opens it again.
- **The app is smaller**, 8.0 MB on disk instead of 9.4, and does the same: each piece of code is in it once.
- Fixed: `battle attach` let go of the session in the middle of a paste over a kilobyte if the key that detaches was in the pasted text, and the rest
  went to the shell that it was started from.
- Fixed: programs in a session were told that this is battle 0.1.2, in `TERM_PROGRAM_VERSION`.

## 0.2.0 · 2026-12-24

- **A new session gets a worktree of its own** in a git repository, with a branch named after the session. No need to think of a name. Turn it
  off under *Change…*, and battle remembers that for the folder. A new branch starts from your own main if that is ahead of the remote's.
- **Closing a session is instant**: <kbd>⌘W</kbd>, or the × of its row. The row is gone at once, and the rest happens behind it, also after battle was
  quit meanwhile. A small card beside the row asks once, and only if the session is at work, waits for your answer, or couldn't be opened again,
  as a shell. What you closed last is the first of the past sessions (⇧⌘T), and Return brings it back.
- **What a worktree had is kept when it goes.** What wasn't committed is kept apart from your branch, and an edited `.env` stays out of git. Open
  the session again from the past ones, and the folder is as you left it. If something can't be kept safely, such as a stash or a rebase that
  isn't done, the folder stays, and battle says why.
- **⌘W** closes the session on screen, as its item in the menu does. With the settings, the introduction or the terminal for a
  moment over it, ⌘W closes that.
- **Most sessions at once** (in the settings, under Sessions; 8 unless you change it, 0 for no limit). With so many open, battle asks before it
  opens one more: see those that rest and close what you are done with, and the new session follows as soon as there is room. If none
  rests, go to one that waits for you. Or open one more, this once. Agents can't open more, and can't change the number. The lead doesn't count. A phone asks too.
- **The last words of each session** stand below its name in the list, where the branch was: how the agent's answer begins, or while it
  works, what you asked for. The branch and the account are on the card beside a row that the pointer rests on.
- **Sessions are easier to tell apart** in the list, and from the projects they belong to. Names of sessions are bold and have more room between
  them; the name of a project is small, at the right, beside the plus that starts a session there.
- **The settings are arranged anew**, in six tabs: Look, Shortcuts, Notices, Sessions, Accounts and Phone. Nothing is folded away, what a setting is
  now stands at the right of its name, and typing anywhere finds one in all the tabs. The colour for what waits for you is picked from
  the Mac's colours, the folder for worktrees from its folders, and the lead's account from yours. The name of a setting in the file shows
  while the pointer is on it.
- **Press a shortcut in the search of the settings** to see what has it. Under Shortcuts each is set by pressing it, and a key that is in use
  can be moved in one step.
- **Every shortcut can be changed**, or taken away with `none`: `battle config key.next cmd+shift+j`. The menus, the keys that show while ⌘ is held
  and the words on the screen follow. A key that something else has is refused, and you hear what has it; so are those that every Mac app has, such
  as ⌘C and ⌘Q. Shortcuts that you had written into `settings.txt` for names that did nothing before count from now on.
- **Phones** have their place there too, and no window of their own any more: ⇧⌘P opens it. The code to add a phone counts only while you see it.
- **Accounts** are in the settings as well, and have no window any more: who each one is, how much of its limits is used, and which is the default. Press a
  name to give it an alias; signing in again, the order, moving and removing are in the menu at the end of its row.
- **Accounts are called by their email.** Claude itself says which that is, and your plan; an alias is yours to give, or not. Names that you gave
  before are aliases now, and everything goes on as it was. Sessions and agents never hear an email from battle.
- **A default account** for Claude and one for Codex, in the settings: a new session takes the account you chose last in that
  project, or else the default. The lead takes the default too, unless you choose one for it. `~/.claude` is called your usual login now.
- **Several accounts of Codex**, each with a sign-in and conversations of its own and with the settings of your `~/.codex`. Codex doesn't tell battle who
  is signed in, so write that down as the alias. `battle start --account NAME -- codex` takes them, and `--account` an email or the beginning of a name.
- **What `agy` has used of its limits** stands beside Claude's: in the list, on its card, in the window about usage and in the settings. battle asks by
  `agy usage`, a command of agy's own that uses no tokens, only when you look or a session of it ends a turn, and at most once in five minutes. It
  needs agy 1.5.22 or newer. battle never touches its login.
- **The meters below the list say what they are.** The account of the session on screen has its name and a line for each of its limits: how much is used
  and when it starts over. Your other accounts are small rings: the ring is the week, the pie in it the five hours. Point at one for its name, its
  numbers and its sessions, or press it for more. The Mac is one line. All of it is at the end of the list on a phone too.
- **Dozens of accounts** fit: up to three rows of rings, and `+16` for the rest. The usage window has them by program, and keeps the sessions of
  the account that you choose right below it.
- **Codex goes on with its conversation after a restart** also with full access or another account, where it doesn't tell which one it was. If battle
  can't know it, it opens a shell in the folder and says so. A phone lets you choose among the accounts of Codex, too.
- **The lead hands work out sooner.** Asked for something, it starts a session for it instead of looking into the project itself first. When as many
  sessions are open as you want, it says which ones at rest could be closed, and asks. It still knows what it is there for after `/clear`.
- **⌘T** opens the terminal for a moment, and puts it away. ⌃` still does too.
- When macOS keeps battle's notices from you, the settings say so, with a button to the place where that is changed. Once it is, they come without
  starting battle again.
- Four settings are gone that never did anything: `session.program`, `session.model`, `session.folder` and `session.rest`. A file that has
  them is still fine.
- Fixed: `battle start --account NAME -- codex` ran codex with its usual login and said nothing.
- Fixed: the lead's folder was called "meta", and so was the lead wherever the name of its folder is shown.
- Fixed: the shortcut that moves a session in the list went on working after it was changed, beside the new one.
- Fixed: a changed shortcut could do one thing with Latin letters and another with Korean ones.
- Fixed: brought back after a restart of the Mac, the lead was a session like any other, in a project named "meta", and no longer knew what
  the lead is to do.

## 0.1.2 · 2026-12-24

- **An introduction, to be tried and not read.** The first time battle opens, a practice session has a question for you, the lead takes a
  request, you pick a theme, and your first session starts. Esc skips it. *Introduction…* in the battle menu shows it at any time, and your
  own sessions go on behind it.
- **The tiles are gone.** battle shows the list and one session. Six terminals that move side by side ask for more attention than it
  wants to take. ⌘\, the shortcuts for tiles, their settings and `battle tiles` went with them. The shortcut that moves a session in the
  list stays, ⇧⌥⌘ with an arrow, and is called `key.move` now, no longer `key.tiles.move`.
- **Roll a theme.** The last of the themes, in the settings and in the menu View → Theme, is a die: each press makes one that nobody has
  made, and words are easy to read on all of them. `battle theme roll` does it too, and says the number that gives the same one again.
- **The lead** knows what to do when you ask it to tidy up, to go on with what was left, or to have some work done with another account.
- **Output that comes in large pieces**, as from `cat` with a large file, is on the screen in half the time, with less work for
  the Mac. What a program writes line by line comes as fast as before: there the program and macOS are the limit.
- **The app is smaller**: 8.6 MB on the disk, from 9.3. The phone's page is a third of what it was to load.
- Fixed: a program that wrote a hundred megabytes or more with many colours could get so far ahead that a part was missing above the
  screen. It now waits for the screen a little instead. This holds for sessions that are started from now on.

## 0.1.1 · 2026-12-24

- **The phone opens a session where you left off reading**, if more has come since than fits on the screen: the first line you haven't
  seen is at the top, below a thin line. Otherwise, and when a question waits, it opens at the end as before.
- **A picture from the phone**: a button among the keys takes a photo or a screenshot to the Mac and puts its path into what you are
  writing. Nothing is sent until you send it. HEIC becomes JPEG, large ones become smaller, and where a photo was taken is left out.
- **Paste on the phone** is a button beside the field, and behind the dots: text, or a picture that you copied.
- **On the phone the lines above are scrolled by the browser itself**, with its own momentum and its give at either end, also in
  programs with the whole screen, such as Claude Code's.
- Pictures that you pasted stay for as long as a conversation that can be resumed names them, and not only for a week.
- **Settings** open with ⌘, in the place of the terminal, and the list stays beside them. The few that people change come first, the
  others are folded in groups, and one field finds any of them, in English, in Korean or by its name. What you change is there at once.
  What an agent changed says so, and can be taken back. *Claude Accounts…* is a button there and stays in the menu; ⌘, no longer opens it.
- **Focus** (⇧⌘F, or the menu View): nothing calls until you end it. No notices, no number on the Dock and no
  yellow; beside the window's buttons it says how many wait. Once you leave the Mac, a phone tells you again. When you end it, all of them are where they were.
- **Put off a question** (the menu of its row, or the menu Session): until the session you are at is done, or for 30 minutes. Until then
  it doesn't call, and its row says when it will. Going there yourself ends that. The agent isn't told.
- **Loose ends** (the menu Session): the sessions that ended or have rested for a day, one at a time, with what you asked for, what came
  of it and whether the worktree has anything to lose. Close it, continue, or leave it as it is. It only opens when you open it.
- **VoiceOver** finds the terminal, as text by line, word and character, and the tiles. A row of the list also says for how long a session has
  been so, and when one begins to wait for you that is said once. Nobody has worked with it yet: `docs/ACCESS.md` has what is known.
- **Whose limits these are**: with sessions of more than one Claude account, the bottom of the list has a line for each of these accounts,
  with one bar for the five hours and one for the week. The account of the session in view stands out. The same on the phone. With one
  account it is as before, and has its name if there are others.
- **Usage** (a click on those lines, or *Usage…* in the menu View): for each account how its five hours or its week were used up so far,
  when that was seen and when it resets, and below it the sessions that ran as the account with the tokens they wrote. It has what Claude
  Code said by itself and what is on this Mac. battle asks Anthropic nothing, and keeps eight days of these numbers in a file of its own.
- Fixed: where the phone shows the words of a terminal, reading further up could throw one to the end, if the agent had said the same few
  lines before.
- Fixed: after a while in another app the page on the phone could stand too low, with a gap at the top.
- Fixed: the keyboard of an iPhone could cover the field that one writes in, when iOS told its height late or wrong.
- Fixed: on the phone the name of a picture that its program broke over two indented lines was looked for by its second half alone.

## 0.1.0 · 2026-12-23

The first version. For Macs with Apple silicon and macOS 15 or newer; so far it has only been used on macOS 27.

- **Sessions** in real terminals, kept by a process of their own: they run on when the window closes, when the app quits and
  when it is replaced. After a restart of the Mac, battle offers to resume the conversations of `claude`.
- **A list that says who waits.** One row at a time is yellow. ⌘J goes there, and back to where you were when none waits. The rows
  move only when you drag them.
- **Before and after a visit**: a card under the pointer, and a strip under the terminal, with what you asked for last, what was
  done since and what is asked now. For Claude Code and Codex.
- **Tiles**, up to six terminals side by side, and a shell that comes down with ⌃`.
- **Copying** gives text as it was written: without the breaks, bars and margins that a program drew. ⌥⌘C copies what is on the screen.
- **One name** for a session here and its conversation in Claude Code: `/rename` there and a rename here follow each other.
- **Worktrees** made with a session and removed only if nothing would be lost.
- **`battle` as a command**: sessions send each other letters, hand out work and share a list of it. The *lead* is a session for that.
- **A phone or another computer** as a second screen, in the browser and over Tailscale, with notices on an iPhone if you
  allow them. It can open a terminal too, in the folder of a session, and close a session.
- **What the Mac is doing**: which session used the CPU, the memory and the disk, and when. Above that, how much of the limits of
  its Claude account the session in view has used, as far as `claude` said so.
- Themes, fonts and other settings in a text file, by `battle config` and `battle theme`. English and Korean.

What isn't there yet is in the [README](README.md#what-isnt-there-yet).
