Feature: Work log
  As an agent or a person on the fleet
  I want an append-only record of what was done, one file per day
  So that past work can be found, cited, and trusted

  @R-WL-001
  Scenario: An entry records a fact and changes only by a later append
    Given a work log with one entry titled "Unit landed"
    When I append the text "Merged after review" to that entry
    Then the entry still holds its original title and body
    And the entry shows one append with the text "Merged after review"

  @R-WL-001
  Scenario: Entries and appends can be read by people and agents as YAML and Markdown
    Given a work log with one entry that has an append
    When I show the entry and export the day as Markdown
    Then the shown entry is one YAML document with the title and the append
    And the export is Markdown with one heading for the entry

  @R-WL-001
  Scenario: The log has no edit command for an existing entry
    Given a work log with one entry
    When I run the tool with the command edit
    Then the tool refuses the command as unknown
    And the entry is unchanged

  @R-WL-002
  Scenario: A new entry goes into one file named for today's date inside a month folder
    Given an empty work log root in the zone America/New_York
    When I add an entry titled "Started" with type progress
    Then the root holds a folder named for the month with the suffix usnyc
    And that folder holds one file named for today's date with the extension yaml
    And the output prints the resolved file the tool used

  @R-WL-002
  Scenario: The tool never takes a file name for a command that works on today
    Given an empty work log root
    When I add an entry and pass a file name for the day
    Then the tool refuses the switch as a usage error
    And no file is created

  @R-WL-002
  Scenario: Two writers add entries at the same time and neither entry is lost
    Given a work log with one day file
    When two agents add an entry each at the same moment
    Then the day file holds both entries with different ids
    And the day file is valid YAML

  @R-WL-002
  Scenario: The root comes from the environment variable before the configuration key
    Given the variable WORK_LOG_ROOT names one folder and the configuration key paths.work_log names another
    When I add an entry
    Then the entry is written under the folder the variable names
    And nothing is written under the folder the key names

  @R-WL-002
  Scenario: A configured root that is not an absolute or home-relative path is refused
    Given the configuration key paths.work_log holds a relative path
    When I add an entry
    Then the error code is invalid_work_root with exit 1
    And the error names the key and the configuration file
    And nothing is written

  @R-WL-002
  Scenario: Strict mode refuses a command that has no work root
    Given the variable WORK_LOG_FLEET is non-empty and no work root or override exists
    When I add an entry
    Then the error code is no_work_root with exit 1
    And nothing is written

  @R-WL-002
  Scenario: Lock files stay out of the log folder
    Given an empty work log root
    When I add an entry
    Then the log root holds no lock file
    And the lock file sits in the state folder

  @R-WL-003
  Scenario: Entry ids are stable and unique inside a day
    Given a work log with two entries added today
    When I list today's entries
    Then the two entries have different ids
    And each id is the same on a second listing

  @R-WL-003
  Scenario: A delete without force is refused and removes nothing
    Given a work log with one entry
    When I delete that entry without --force
    Then the error code is force_required with exit 17
    And the entry is still in the day file

  @R-WL-003
  Scenario: A forced delete removes only the named entry
    Given a work log with two entries
    When I delete the first entry with --force
    Then the day file holds only the second entry

  @R-WL-003
  Scenario: A delete of an unknown id is an error and deletes nothing
    Given a work log with two entries
    When I delete one known id and one unknown id with --force
    Then the tool reports an error for the unknown id
    And both entries are still in the day file

  @R-WL-003
  Scenario: Deleting a day's log with force keeps the month folder
    Given a work log whose day file has three entries
    When I delete today's log with --log and --force
    Then the day file is gone
    And the month folder is still there

  @R-WL-004
  Scenario: The first entry stores the home zone in the root file
    Given an empty work log root and the host zone Europe/Paris with TZ set to America/New_York
    When I add an entry
    Then the root file holds the timezone America/New_York
    And the root file kind is agent-fleet-work-log-root

  @R-WL-004
  Scenario: A host with no readable zone name cannot start a log
    Given an empty work log root and no TZ value and no zone name on the host
    When I add an entry
    Then the error code is timezone_unknown
    And the remedy names the timezone command
    And nothing is written

  @R-WL-004
  Scenario: The log zone does not follow the host zone
    Given a work log with the zone America/New_York
    When I add an entry from a host whose zone is Asia/Tokyo
    Then today's file is named for the date in America/New_York
    And the stored time carries the America/New_York offset and not Z

  @R-WL-004
  Scenario: Changing the zone needs force
    Given a work log with the zone America/New_York
    When I run timezone Europe/Paris without --force
    Then the error code is force_required with exit 17
    And the error names the corrected command
    And the root file still holds America/New_York

  @R-WL-004
  Scenario: A forced zone change keeps the creation time and reports both zones
    Given a work log with the zone America/New_York and a recorded creation time
    When I run timezone Europe/Paris with --force
    Then the output holds old_timezone America/New_York and timezone Europe/Paris
    And the root file keeps its creation time and has a new updated time

  @R-WL-004
  Scenario: Existing folders are never renamed after a zone change
    Given a work log with a month folder suffixed usnyc
    When I change the zone to Europe/Paris with --force and add an entry
    Then the old month folder keeps its name
    And a new month folder with the Paris code holds the new entry

  @R-WL-004
  Scenario: A zone name that differs from a table entry only in case is accepted with a note
    Given a work log with the zone America/New_York
    When I run timezone europe/paris with --force
    Then the stored zone is Europe/Paris
    And the output holds a note about the corrected spelling

  @R-WL-004
  Scenario: Setting the zone it already has needs no force and changes nothing
    Given a work log with the zone America/New_York
    When I run timezone America/New_York without --force
    Then the command exits 0
    And the root file is unchanged

  @R-WL-004
  Scenario: A zone name outside the table is refused
    Given a work log with the zone America/New_York
    When I run timezone Mars/Olympus with --force
    Then the error code is timezone_unknown
    And the root file is unchanged

  @R-WL-004
  Scenario: The timezone command with no name reports the root file, the zone, and the host zone
    Given a work log with the zone America/New_York
    When I run timezone with no name
    Then the output holds the root file path, the timezone, and the host_timezone

  @R-WL-004
  Scenario: A history entry is marked as a backfill
    Given a work log with the zone America/New_York
    When I run add-history for a past date with a title and a type
    Then the entry holds historical true and a recorded_at time
    And the entry's created time is that date at midnight in the log zone

  @R-WL-004
  Scenario: A history entry takes its time from the time switch
    Given a work log with the zone America/New_York
    When I run add-history for a past date with --time 14:30
    Then the entry's created time is that date at 14:30 in the log zone

  @R-WL-004
  Scenario: A history entry dated after today is refused
    Given a work log with the zone America/New_York
    When I run add-history for a date after today in that zone
    Then the error code is date_in_future
    And nothing is written

  @R-WL-004
  Scenario: A history date that is not a calendar date is a usage error
    Given a work log with the zone America/New_York
    When I run add-history for the date 2026-02-30
    Then the command exits 2
    And the error names the form YYYY-MM-DD

  @R-WL-004
  Scenario: A missing root file is repaired from the newest day file
    Given day files in a folder with the suffix usnyc and no root file
    When I run a write command
    Then a root file is written with the zone America/New_York
    And the output holds a created note naming the day file

  @R-WL-004
  Scenario: A read command repairs in memory only
    Given day files in a folder with the suffix usnyc and no root file
    When I list entries
    Then the output holds a would_create note
    And no root file is written

  @R-WL-005
  Scenario: An entry holds a title, a body, and appends
    Given a work log
    When I add an entry with a title, a body, and later append a text
    Then the shown entry holds the title and the body
    And the shown entry holds one append with the time, the author, and the text

  @R-WL-005
  Scenario: The day file does not repeat the date or the zone
    Given a work log with one entry
    When I read the day file text
    Then the file holds no date field and no zone field
    And the file kind is agent-fleet-work-log-day

  @R-WL-005
  Scenario: The body is set once
    Given a work log with an entry that has a body
    When I append a text to the entry
    Then the body is unchanged
    And the text is stored as an append

  @R-WL-005
  Scenario: An append earlier than the last recorded time is refused
    Given a work log whose last recorded time is later than the tool's clock
    When I append a text to an entry
    Then the tool reports an error
    And nothing is written

  @R-WL-005
  Scenario: An append without a derivable author is a usage error
    Given a work log with one entry and no agent name that can be derived
    When I append a text to the entry
    Then the command exits 2
    And the error names AGENT_FLEET_AGENT

  @R-WL-005
  Scenario: A repeated add with the same key returns the existing entry
    Given a work log with an entry added with the key "unit-1"
    When I add another entry with the key "unit-1"
    Then the output holds created false and the citation of the first entry
    And the day file holds one entry

  @R-WL-005
  Scenario: A repeated add with equal fields and no key returns the existing entry
    Given a work log with an entry added with a title, type, and body
    When I add an entry with the same title, type, and body and no key
    Then the output holds created false and the citation of the first entry
    And the day file holds one entry

  @R-WL-005
  Scenario: A redaction replaces only matching text and keeps the entry
    Given a work log with an entry whose body holds the word "secret-token"
    When I run redact with the match "secret-token" and --force
    Then the body holds "[redacted]" in place of the matched text
    And the entry keeps its id, its title, and its times

  @R-WL-006
  Scenario: An id is W- and a lowercase hex counter, starting at 01 each day
    Given an empty work log root
    When I add two entries on one day
    Then the ids are W-01 and W-02

  @R-WL-006
  Scenario: The counter widens by a pair of digits after ff
    Given a work log whose day file has the counter at ff
    When I add an entry
    Then the new entry id is W-0100

  @R-WL-006
  Scenario: The counter restarts on a new day
    Given a work log whose yesterday file has entries up to W-05
    When I add an entry today
    Then the new entry id is W-01

  @R-WL-006
  Scenario: An entry is cited with its date, zone code, and id
    Given a work log with the zone America/New_York and one entry
    When I list the entry
    Then its citation has the form YYYY-MM-DD@usnyc:W-01

  @R-WL-006
  Scenario: A bare id means today
    Given a work log with one entry added today
    When I show the id W-01
    Then the entry added today is shown

  @R-WL-006
  Scenario: A citation that matches two files lists the full forms
    Given a work log with a day file in each of two zone folders for one date
    When I show the citation of that date with W-01
    Then the error lists each full form with its zone code
    And the full form with the zone code is accepted

  @R-WL-007
  Scenario: Add prints the citation and created true
    Given a work log
    When I add an entry titled "Started" with type progress
    Then the output holds the citation of the new entry
    And the output holds created true

  @R-WL-007
  Scenario Outline: Add accepts each entry type
    Given a work log
    When I add an entry with type <type>
    Then the entry is stored with type <type>

    Examples:
      | type     |
      | done     |
      | progress |
      | finding  |
      | handoff  |
      | note     |

  @R-WL-007
  Scenario: An unknown entry type is refused
    Given a work log
    When I add an entry with type chatter
    Then the tool refuses the type
    And nothing is written

  @R-WL-007
  Scenario: An entry can carry a task, repositories, and references
    Given a work log
    When I add an entry with a task id, two repositories, and a reference
    Then the shown entry holds the task, both repositories, and the reference

  @R-WL-007
  Scenario: Append prints the citation and the time
    Given a work log with one entry
    When I append the text "Checked" to the entry
    Then the output holds the citation and the time of the append

  @R-WL-007
  Scenario: The older spellings of switches are accepted
    Given a work log
    When I add an entry with --kind done and append with --note
    Then both commands succeed
    And the entry has type done and one append

  @R-WL-007
  Scenario: List defaults to today and shows one summary per entry
    Given a work log with two entries today and one entry yesterday
    When I run list with no switches
    Then the output holds two summaries
    And each summary holds the citation, type, title, created time, append count, and zone

  @R-WL-007
  Scenario: List over a range prints days in date order, earliest first
    Given a work log with entries on three consecutive days
    When I run list with --from the first day and --to the third day
    Then the entries come out in date order, earliest first

  @R-WL-007
  Scenario: A day with no file adds nothing to a range
    Given a work log with entries on the first and third days only
    When I run list for a range of those three days
    Then the output holds the entries of the two days that have files
    And the command exits 0

  @R-WL-007
  Scenario: From alone ends today and says so
    Given a work log with entries on several days
    When I run list with --from only
    Then the range ends today
    And the output holds a defaulted note

  @R-WL-007
  Scenario: To alone starts at the first day of the log and says so
    Given a work log with entries on several days
    When I run list with --to only
    Then the range starts at the first day of the log
    And the output holds a defaulted note

  @R-WL-007
  Scenario: A date together with a range is a usage error
    Given a work log with entries
    When I run list with --date and --from
    Then the command exits 2

  @R-WL-007
  Scenario: List accepts today and yesterday as dates
    Given a work log with an entry yesterday and one today
    When I run list with --date yesterday
    Then the output holds only the entry of yesterday

  @R-WL-007
  Scenario Outline: List filters narrow the entries
    Given a work log with entries that differ in agent, task, repository, type, and append type
    When I run list with the filter <filter>
    Then only the entries that match the filter are listed

    Examples:
      | filter                |
      | --agent NAME          |
      | --task T-01           |
      | --repo REPO           |
      | --type finding        |
      | --append-type landed  |

  @R-WL-007
  Scenario: The limit keeps the newest entries
    Given a work log with four entries today
    When I run list with --limit 2
    Then the output holds the two newest entries

  @R-WL-007
  Scenario: A list summary shows the last append time as the changed time
    Given a work log with an entry that has an append
    When I list the entry
    Then changed_at is the time of the last append

  @R-WL-007
  Scenario: A list summary of an entry with no append shows its creation time as the changed time
    Given a work log with an entry that has no append
    When I list the entry
    Then changed_at is the created time

  @R-WL-007
  Scenario: A historical entry's summary shows the historical flag and the recorded time
    Given a work log with a history entry
    When I list the entry
    Then the summary holds historical true and recorded_at

  @R-WL-007
  Scenario: Show prints the whole entry with its appends
    Given a work log with an entry that has two appends
    When I show the entry
    Then the output holds the title, the body, and both appends in order

  @R-WL-007
  Scenario: Show places a bare id with the date switch
    Given a work log with an entry on an earlier day
    When I show W-01 with --date for that day
    Then the entry of that day is shown

  @R-WL-007
  Scenario: Export prints Markdown with one heading per entry
    Given a work log with two entries today
    When I export today as Markdown
    Then the output is Markdown with one heading for each entry
    And each sentence of a body sits on its own line

  @R-WL-007
  Scenario: Export marks a historical entry with its recorded time
    Given a work log with a history entry
    When I export its day as Markdown
    Then the entry holds a line starting "Historical: recorded"

  @R-WL-007
  Scenario: Output for one day names the file and the date, and for several days names the files
    Given a work log with entries on two days
    When I list one day and then list both days
    Then the first output holds file and log
    And the second output holds files

  @R-WL-007
  Scenario: Delete of a day's log removes that day's file
    Given a work log with entries today and yesterday
    When I delete today's log with --log and --force
    Then today's file is gone
    And yesterday's file is unchanged

  @R-WL-007
  Scenario: Deleting a log of a date that has two files needs the date and zone code
    Given a work log with a day file in each of two zone folders for one date
    When I delete the log of that date with --force and no zone code
    Then the command exits 2
    And the error lists the full forms

  @R-WL-008
  Scenario: List search uses the shared matcher over titles, bodies, and appends
    Given a work log with one entry whose append text holds the word "regression" and one that does not
    When I run list with --search regression
    Then only the entry with the append is listed

  @R-WL-008
  Scenario: Search follows smart case like the other tools
    Given a work log with one entry titled "Deploy" and one titled "deploy"
    When I search for "deploy" and then for "Deploy"
    Then the lowercase search matches both entries
    And the capitalised search matches only the capitalised title

  @R-WL-008
  Scenario: An invalid search pattern is an argument error that names the pattern
    Given a work log with entries
    When I run list with --search "("
    Then the command fails with an error that names the invalid pattern
    And nothing is changed

  @R-WL-008
  Scenario: Export takes the same search filter
    Given a work log with two entries and one matches "unit"
    When I export with --search unit
    Then the export holds only the matching entry

  @R-WL-009
  Scenario: The skill text tells agents to change the log only with the tool
    Given the work-log skill instructions
    When I read them
    Then they say to change the log only with the tool and never by hand

  @R-WL-009
  Scenario: The skill text tells agents to record entries when they happen and to append instead of rewriting
    Given the work-log skill instructions
    When I read them
    Then they say to record what happened as an entry when it happens
    And they say to add to an entry with append

  @R-WL-009
  Scenario: The skill text limits add-history to backfilling
    Given the work-log skill instructions
    When I read them
    Then they say to use add-history only to backfill a past day
    And they say to use add for what happens now

  @R-WL-009
  Scenario: The skill text sends questions to the decision log and work to the task board
    Given the work-log skill instructions
    When I read them
    Then they say to send questions to the decision log
    And they say to send work to do to the task board

  @R-WL-009
  Scenario: The skill text requires approval before a delete or a forced zone change
    Given the work-log skill instructions
    When I read them
    Then they say never to run delete without the user's explicit approval in the same conversation
    And they say never to run timezone with --force without the user's explicit approval

  @R-WL-009
  Scenario: The skill text names the zone table refresh
    Given the work-log skill instructions
    When I read them
    Then they say to refresh the zone table with refresh_timezone_codes.py when timezone reports an unknown zone that a newer release holds

  @R-WL-010
  Scenario: Redact without force is a dry run that writes nothing
    Given a work log with an entry whose body holds the text "api-key-123"
    When I run redact with the match "api-key-123" and no --force
    Then the output says it is a dry run
    And the output lists the entry that would change
    And the output advises using --force only with the operator's explicit direction
    And the body still holds "api-key-123"

  @R-WL-010
  Scenario: A forced redaction replaces matching text with a marker and keeps the entry and its times
    Given a work log with an entry whose body and append both hold the text "api-key-123"
    When I run redact with the match "api-key-123" and --force
    Then the body and the append each hold "[redacted]" in place of the text
    And the entry keeps its citation, its created time, and the time of the append

  @R-WL-010
  Scenario: A forced redaction leaves text that does not match unchanged
    Given a work log with an entry whose body holds "keep this and api-key-123"
    When I run redact with the match "api-key-123" and --force
    Then the body holds "keep this and [redacted]"

  @R-WL-010
  Scenario: A redaction pattern that is not valid is refused
    Given a work log with entries
    When I run redact with the match "(" and --force
    Then the command fails with an error that names the invalid pattern
    And nothing is changed

  @R-WL-011
  Scenario: A list result states the log zone and the host zone
    Given a work log with the zone America/New_York read from a host in Europe/Paris
    When I list today's entries
    Then the output holds log_timezone America/New_York and host_timezone Europe/Paris

  @R-WL-011
  Scenario: A show result states the log zone and the host zone
    Given a work log with the zone America/New_York read from a host in Europe/Paris
    When I show an entry
    Then the output holds log_timezone America/New_York and host_timezone Europe/Paris

  @R-WL-011
  Scenario: An export opens with a line naming the log zone
    Given a work log with the zone America/New_York
    When I export today as Markdown
    Then the first line of the export names America/New_York

  @R-WL-011
  Scenario: A time is shown converted when the host offset differs from the stored offset
    Given a work log with the zone America/New_York read from a host in Europe/Paris
    When I list an entry created at 09:30 New York time
    Then the summary holds created as stored
    And the summary holds created_host as the same instant in the host zone

  @R-WL-011
  Scenario: No converted time is shown when the offsets are equal
    Given a work log with the zone America/New_York read from a host in America/Toronto on a winter day
    When I list an entry
    Then the summary holds no created_host field

  @R-WL-011
  Scenario: A write from a host in another zone says that days follow the log zone
    Given a work log with the zone America/New_York
    When I add an entry from a host in Asia/Tokyo
    Then the output holds a zone_differs note
    And the note names both zones and says days follow the log zone

  @R-WL-011
  Scenario: A write from a host in the log zone adds no zone note
    Given a work log with the zone America/New_York
    When I add an entry from a host in America/New_York
    Then the output holds no zone_differs note
