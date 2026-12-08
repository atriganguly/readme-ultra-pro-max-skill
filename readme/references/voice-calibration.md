# Voice calibration

Pairs of agent draft and owner edit are kept in the owner's own file, `~/.claude/readme-voice.md`, so that updating or reinstalling the skill does not erase them. The agent reads that file before drafting, and its entries override the profile rules in `voice.md` when they conflict. Entries are newest first.

Format:

```
## YYYY-MM-DD repo-name (profile)
Draft: <text the agent wrote>
Edit:  <text the owner kept>
Rule:  <what the edit teaches, in one line>
```
