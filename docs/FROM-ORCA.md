# Moving from Orca

For the coding agent that a person has asked to do this, in a session of battle (the lead, ⇧⌘L, is a good one) or of Orca. It moves open
conversations of Claude Code. Folders, repositories and worktrees stay where they are, so there is nothing else to move.

It was made for one Mac and worked there. Orca changes often: if something here doesn't fit, stop and tell the person.

## Rules

- **Before you close anything, show the list and ask which ones to move.** Don't touch a session that works or waits for an answer.
- A conversation is never open in both apps. It goes on in battle only after its program in Orca has ended.
- Change none of Orca's files, don't quit or remove Orca, and don't delete a project or a worktree in it: that can delete the folder.
- Don't read logins or the Keychain. Don't print whole environments, or what is said in the conversations.
- One at a time. After the first, let the person look at it before you go on.

## 0. battle itself

If there is no `battle.app` in `/Applications` or `~/Applications`, install it. It needs Apple silicon and macOS 15 or newer:

```bash
brew install --cask midagedev/tap/battle
```

Without Homebrew, the person takes the disk image from <https://github.com/midagedev/battle/releases/latest> and drags battle to Applications.
Then `open -a battle`, and let the person answer what it asks at its first start. Orca stays open beside it.

## 1. The account

If Claude Code in Orca runs with an account that Orca manages, the person opens *Accounts…* in the battle menu, and *Import from Orca…*.
battle uses the same folder, so there is no new login. Who logged in with `claude` alone has nothing to do.

Keep to the account that each conversation has now.

## 2. What is open

It needs `python3` and Orca's own command, `orca`. Get the script, and read it before you run it:

```bash
curl -fsSLo /tmp/from-orca.py https://raw.githubusercontent.com/midagedev/battle/main/tools/from-orca.py
python3 -I /tmp/from-orca.py list       # changes nothing
```

A line has the terminal, whether it can go now, the account in battle (`-` is the usual one), whether it runs without asking (`full`), the
folder and the name. `it is busy` works, and `it is shell` has a command in the background that would end. For terminals of other
programs, see `orca terminal list` and ask what to start again. Codex goes on with `codex resume`.

## 3. Each one that the person chose

```bash
python3 -I /tmp/from-orca.py move HANDLE
```

This closes the terminal in Orca, waits until the program has ended, and goes on with the same conversation in battle, with the same
permissions. If it doesn't end within 30 seconds, nothing is started. A session that asks for permission can't start one that doesn't, so
the person may have to run that line in a terminal.

**The session that you are in** goes last. Commit or write down what is open first: subagents and commands in the background end with it.

```bash
python3 -I /tmp/from-orca.py me --name 'a name'
```

Then the person types `/exit`, and a few seconds later the conversation is open in battle. It does nothing until they say so.

**If something fails**, the conversation is on the disk as it was. The script says the command that opens it: `claude --resume` with its number,
in its folder. What `me` did is in `~/Library/Application Support/battle/from-orca.log`.

## 4. Afterwards

Say what moved, what didn't, and why. Leave Orca installed for some days. Its folders have the logins of the accounts that were imported:
**before the person removes Orca**, they move each one in *Accounts…* with *Move to battle…*, in the menu at the end of its row, and log in again.
