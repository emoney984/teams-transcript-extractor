# Teams Transcript Extractor

A Power Automate flow that saves your Microsoft Teams meeting transcripts to OneDrive for Business as Word documents.
It is a starting point for any organization that uses Teams and Microsoft 365.

**Read [Disclaimers](#disclaimers-read-before-you-import) and [Settings to review](#settings-to-review) before you turn
the flow on.** Some values are built in and may not suit you.

> **For people and AI agents:** make every change in the Power Automate designer, not by editing the JSON or the zip.
> The files in `src/` are for reading and version history. After any change, save the flow and test it in your own
> environment.

## How it works

Every 10 minutes, the flow:

1. reads the last 24 hours of events from one Outlook calendar
2. finds events whose body has a `teams.microsoft.com/meet/` link
3. looks up each meeting and its transcripts
4. fills in a Word template with the subject, start time and transcript
5. saves the document in `/Meeting Transcripts`, unless a file with that name already exists

File names look like `2026-01-15_09h30_PST_Weekly sync_Session-09h32.docx`.

## Disclaimers: read before you import

### Accounts and licenses

- **OneDrive for Business is required.** Personal OneDrive does not work with this flow.
- **A Microsoft 365 work or school account is required**, with Outlook and Teams. Personal accounts are not supported.
- **Word Online (Business) is a premium connector.** Check that your Power Automate license covers it.
- **Your organization's policies may block the flow.** Data loss prevention (DLP) policies, connector restrictions or
  Teams settings can stop it. Ask your administrator if a connector or transcript is unavailable.

### Transcripts and access

- **The flow does not record or transcribe meetings.** Transcription must be allowed by your organization and turned on
  in each meeting.
- **The flow only gets what your account may access.** Meetings organized by other people or other organizations may
  fail. Test both your own meetings and ones you were invited to.
- **It runs as you.** It uses your connections and saves to your OneDrive.

### Privacy

- Transcripts can hold personal, confidential or privileged information. Follow your organization's rules and local law
  on consent, recording, storage, sharing and retention.
- The flow does not filter meetings by sensitivity. Any transcript it can read from the chosen calendar is saved.
- Check who can open the `/Meeting Transcripts` folder before you turn the flow on.

### The package

- **The calendar, OneDrive location, template file and connections are placeholders.** The original values were private.
  The flow will not work until you set your own, as described below.
- **Test it in a non-production environment first.** Every organization's setup and policies differ.
- It uses the legacy package format, not a Power Platform solution.
- It is provided as is, without warranty or support. It is not affiliated with or endorsed by Microsoft.

## Set up

### 1. Create the folders and Word template

The template is not included.

1. In OneDrive for Business, create `/Meeting Transcripts` and `/Meeting Transcripts/Templates`.
2. In desktop Word, turn on the **Developer** tab and add three **plain text content controls**. In each control's
   properties, set the title: `Subject`, `Start` and `Transcript`. For `Transcript`, also allow carriage returns.
3. Save it as `/Meeting Transcripts/Templates/TranscriptTemplate.docx`.

### 2. Import the flow

1. Download [`dist/TranscriptExtractor.zip`](dist/TranscriptExtractor.zip).
2. In Power Automate, go to **My flows > Import > Import Package (Legacy)** and upload it.
3. Choose **Create as new** for the flow, and select your own connection for each connector.

### 3. Replace the placeholders in the designer

1. In **Get calendar view of events (V3)**, choose your calendar.
2. In **Populate a Microsoft Word template**, choose your OneDrive location and template file. Your template's fields
   should then appear. Fill them in:

   | Field | Value |
   |---|---|
   | Transcript | **Outputs** of the `TranscriptText` step |
   | Subject | the calendar event's **Subject** |
   | Start | the calendar event's **Start time** |

   Clear any leftover fields with numeric names. They belong to the original template.

### 4. Review the settings, then test

1. Go through [Settings to review](#settings-to-review) and change what you need.
2. Save the flow and test it with a recent meeting that has a transcript.
3. Check the file name, the times and the Word document before you leave the flow on.

## Settings to review

The flow was built in British Columbia, Canada, so its time settings use Pacific time. Make these changes in the
designer.

| Setting | Built-in value | Step to change |
|---|---|---|
| Time zone in file names | Pacific time | `TranscriptFileName` |
| Schedule | every 10 minutes, from 14 December 2026, in `British Columbia Standard Time` | `Recurrence` |
| How far back it looks | 24 hours | `StartDate` |
| Save folder | `/Meeting Transcripts` | `Get file metadata using path` and `Create file` |
| Template location | `/Meeting Transcripts/Templates/TranscriptTemplate.docx` | `Populate a Microsoft Word template` |

- **Time zone:** outside Pacific time, file names will show the wrong local time until you change this. In the
  `TranscriptFileName` expression, replace every `Pacific Standard Time` with your Windows time zone name, such as
  `Eastern Standard Time` or `GMT Standard Time`. Also change or remove the part that adds `PDT` or `PST`, which
  compares the UTC offset with `-07:00`. Check the label in both summer and winter.
- **Start time in the document:** this is the value Outlook returns, normally in UTC. It is not converted to local time.
- **Schedule:** every 10 minutes is 144 runs a day. Run less often if you are close to your Power Automate limits.
- **Look-back period:** transcripts that appear after a meeting has left the 24-hour window are missed. A longer period
  catches more, but uses more actions in each run.
- **Save folder:** change the folder in both steps. If they differ, the check for existing files will not work.

## Known limits

- **Meeting links:** only `teams.microsoft.com/meet/` links are found. Older `teams.microsoft.com/l/meetup-join/` links
  are skipped. The link is read from the invitation's body, so edited or unusual invitations may fail.
- **One calendar:** other and shared calendars are not checked.
- **Duplicates:** the flow recognizes saved transcripts by file name only. If you rename, move or delete a file, or the
  meeting's subject or time changes, it may be saved again while the meeting is in the look-back period.
- **Same-minute transcripts:** if one meeting has two transcripts created in the same minute, only the first is saved.
- **File names:** `/ \ : * ? " |` are replaced or removed from subjects, but `<` and `>` are not. Those characters, or
  very long subjects, may stop a file from saving.
- **Failed lookups:** if the flow cannot find a meeting, the later steps may still run and mark the run as failed. If
  this happens often, review the **Configure run after** settings on `TranscriptLookupError` and `Apply to each 1`.
- **Expected "failed" step:** `Get file metadata using path` shows a 404 error when a transcript has not been saved yet.
  This is how the flow knows to create the file.
- **Other file check errors:** if that step fails for any reason other than 404, the transcript is skipped in that run.

## For maintainers

Make changes in the Power Automate designer, test them, then export the package and clean it. The scripts need Python 3
and Git. They replace private details and do not change the flow logic.

```bash
git config core.hooksPath .githooks                # once per clone: turns on the pre-commit check
python scripts/clean_export.py path/to/export.zip  # replace src/ with a cleaned export
python scripts/check_private.py                    # look for private details
python scripts/build.py                            # rebuild dist/TranscriptExtractor.zip
```

Never commit a raw export: it holds your email address, tenant ID and connection details. For extra protection, list
your own private terms in `private-terms.txt`, which Git ignores.

## License

[MIT](LICENSE)
