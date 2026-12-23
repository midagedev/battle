# Security

Please report a hole in private: on GitHub, *Security → Report a vulnerability* of this repository. Not in an issue. One person
looks after battle, so an answer may take some days. Only the latest version gets fixes.

What matters most here:

- somebody on the network, or a phone that wasn't allowed, who can see or type into a session (`src/phone/guard.rt`)
- a program in a session that gets another one to act as if the person had said so: an answered question, a permission, full access
- text shown in a terminal that makes battle run or open something without a click
- anything that reads, keeps or passes on a login

Not a hole by itself: a program in a session can do what you can do on your Mac. A terminal is no sandbox. The sessions' sockets in
`~/.tarae` are open to all programs of the same user.
