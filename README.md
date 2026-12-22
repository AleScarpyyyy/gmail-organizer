# Gmail Organizer

A skill for Claude that sorts a Gmail inbox into category labels and sets up Gmail filters, so new mail is filed the moment it arrives.

- **Gmail filters** run on Google's servers and file mail from known senders, even with your computer off.
- **The skill** proposes the categories, builds the filters and sorts what they miss.

It only sorts: the skill tells Claude never to delete mail, reply, unsubscribe or click links.

## Requirements

- Claude with skills enabled
- A Gmail connector that can search mail, manage labels and change labels on threads
- Python 3.8+ (standard library only)

## Install

**Claude Code:** copy the `gmail-organizer` folder into `~/.claude/skills/`.

**Claude app:** zip the `gmail-organizer` folder and upload it as a skill in the settings.

Then ask Claude, for example: *"Organize my Gmail inbox"*.

## Using the script on its own

`build_filters.py` turns a rules file into Gmail filters without Claude. The format is described in [rules-format.md](gmail-organizer/references/rules-format.md), and [categories.template.json](gmail-organizer/references/categories.template.json) is a starting point: add your senders to it first.

```sh
python gmail-organizer/scripts/build_filters.py gmail-rules.json --check
python gmail-organizer/scripts/build_filters.py gmail-rules.json gmail-filters.xml
```

Import the XML in Gmail: Settings > See all settings > Filters and Blocked Addresses > Import filters.

## Privacy

Your `gmail-rules.json` reveals who writes to you. Keep it out of public repositories; this one ignores it, along with the generated filter files.

## License

[MIT](LICENSE)
