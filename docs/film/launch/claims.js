// The numbers of the film. They come from the comparison (tools/compare, docs/COMPARE.md) and docs/SIZE.md, and from nowhere else, with
// what they were measured under. While `placeholder` is true check.cjs lets no final film through. A bar whose number is null isn't drawn.
window.CLAIMS={placeholder:false,
  memory:{title:'Memory, ten sessions',note:'30 s after the last output. All processes,\nno agents. M4 Pro, macOS 27.2, Dec 2026.',
    bars:[['battle',133],['Ghostty',542],['T3 Code',688],['Orca',1068]]},
  size:{title:'The whole app is under',big:'10 MB',note:'On disk, for Apple silicon.'},
  // The seconds are those of the take `logs`, the round nearest to the middle of 60 (1.12). The film shows a tenth.
  pour:{title:'100 MB of text at once',took:1.14,note:'Real time: plain text, from Enter\nto its last line. M4 Pro, Dec 2026.'},
  engine:{title:'Read by the engine alone',big:'344',unit:'MiB/s',note:'What a full-screen program writes, 120×40,\nand not painted. M4 Pro, as built in battle.'},
  rush:{title:'To draw another session',big:'7',unit:'ms',note:'Real time, as our tests drive it.\n40 sessions of 10,000 lines each.'}};
