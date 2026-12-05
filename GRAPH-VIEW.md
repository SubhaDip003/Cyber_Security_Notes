---
tags:
  - vault-hub
---

# Graph view hub

Central anchor for **Obsidian global graph**. Each link below connects this note to a topic **INDEX** (which links to all lessons in that topic).

Open **Graph view** with the default filter: scripts and raw attachments are hidden; colors match topic folders (see `.obsidian/graph.json`).

## Study topics

- [AD-PenTest](AD-PenTest/INDEX.md)
- [AI-LLM-Security](AI-LLM-Security/INDEX.md)
- [Cloud Security](Cloud%20Security/INDEX.md)
- [HTB](HTB/INDEX.md)
- [Practical-Ethical-Hacking](Practical-Ethical-Hacking/INDEX.md)
- [tools](tools/INDEX.md)
- [VAPT](VAPT/INDEX.md)
- [WAPT](WAPT/INDEX.md)

## Meta

- [Vault hub](README.md)
- [User guide](USER-GUIDE.md)

## Tips

1. **Local graph** (from any note): shows that note’s neighborhood — good for one module.
2. **Regenerate INDEX** after adding notes so new pages connect to the topic hub:  
   `python vault-sessions/_vault-scripts/generate_topic_indexes.py`
3. Optional **lesson tags** in frontmatter (e.g. `tags: [aws, iam]`) show as tag nodes when *Show tags* is on.