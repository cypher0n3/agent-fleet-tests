Feature: Decision log
  As an operator and the agents who work for the operator
  I want one file of numbered cards that records decisions owed, open questions, and standing rulings
  So that every operator ruling has an id, a verbatim quote, and a clear status

  @R-DL-001
  Scenario: The file named by the file switch wins
    Given a log file at an explicit path and the variable "DECISION_LOG_FILE" set to another path
    When I list cards with the file switch naming the explicit path
    Then the report names the explicit path as "file"

  @R-DL-001
  Scenario: The variable wins over the work root file
    Given the variable "DECISION_LOG_FILE" set to a path
    And a fleet work root that holds its own decisions file
    When I list cards
    Then the report names the variable's path as "file"

  @R-DL-001
  Scenario: Inside a fleet work root the log is the decisions file under the root
    Given a fleet work root with the default root directory "agents" and no file switch or variable
    When I list cards from inside the work root
    Then the report names "_data/decisions.yaml" under the work root as "file"

  @R-DL-001
  Scenario: The configured decision log path repoints the file
    Given a fleet work root whose configuration sets "paths.decision_log" to another file
    When I list cards from inside the work root
    Then the report names the configured file as "file"

  @R-DL-001
  Scenario: Outside a fleet the per-user log is used
    Given no file switch, no variable, and no fleet work root
    When I list cards
    Then the report names "decision-log/decisions.yaml" under the user data home as "file"

  @R-DL-001
  Scenario: Strict mode refuses the per-user fallback
    Given no file switch, no variable, and no fleet work root
    When I list cards in strict mode
    Then the error is "no_work_root"
    And the exit code is 1

  @R-DL-001
  Scenario: Strict mode still accepts an explicit file
    Given a log file at an explicit path
    When I list cards in strict mode with the file switch naming that path
    Then the list is printed and the exit code is 0

  @R-DL-001
  Scenario: Every command prints the file and the log identifier first
    Given an initialized log
    When I list cards
    Then the first keys of the report are "file" and "log"

  @R-DL-001
  Scenario: Init creates missing parent directories
    Given a log path whose parent directories do not exist
    When I run init for that path
    Then the file exists and the parent directories were created

  @R-DL-001
  Scenario: Init fails when the file already exists
    Given an initialized log
    When I run init for the same path
    Then the command fails
    And the file is unchanged

  @R-DL-001
  Scenario: The log identifier is checked
    Given a log path
    When I run init with the log identifier "Bad Id"
    Then the command is a usage error

  @R-DL-001
  Scenario: The per-user log defaults its identifier to quartermaster
    Given the per-user log path
    When I run init with no log identifier
    Then the log identifier is "quartermaster"

  @R-DL-001
  Scenario: A citation names the log identifier
    Given an initialized log with the identifier "alpha" and one card "D-01"
    When I show "alpha:D-01"
    Then the card "D-01" is printed

  @R-DL-001
  Scenario: Another log's citation is a general error
    Given an initialized log with the identifier "alpha" and one card "D-01"
    When I show "beta:D-01"
    Then the error is "general_error"
    And the exit code is 1

  @R-DL-001
  Scenario: A write keeps comments and layout
    Given a log file with a comment line and a card
    When I add another card
    Then the comment line is still in the file

  @R-DL-001
  Scenario: A write that fails validation changes nothing
    Given an initialized log with one card
    When I add a decision with two options and no recommendation
    Then the command is a usage error
    And the file is unchanged

  @R-DL-001
  Scenario: A reader leaves the file unchanged
    Given a log file that needs repair in memory
    When I list cards
    Then the file on disk is unchanged

  @R-DL-001
  Scenario: A second writer waiting too long exits 12
    Given a writer that holds the lock on the log
    When I add a card and the wait runs out
    Then the exit code is 12

  @R-DL-002
  Scenario: The caller is recorded from the shared caller rule
    Given a caller that the shared caller rule resolves to "build-1@alpha"
    When I add a decision and then answer it
    Then the answer records "recorded_by" as "build-1@alpha"

  @R-DL-002
  Scenario: The tool takes no switch that names the caller
    Given the help text of the answer command
    When I look for a switch that sets the recording caller
    Then there is none

  @R-DL-002
  Scenario: A name that starts with an underscore is never recorded
    Given a caller whose resolved name starts with an underscore
    When I answer a card
    Then the answer holds no "recorded_by" agent

  @R-DL-003
  Scenario: The first card id is D-01
    Given an initialized log with no cards
    When I add a decision with two options and a recommendation
    Then the card id is "D-01"
    And the "last_card" counter is "01"

  @R-DL-003
  Scenario: Card ids widen a pair at a time after ff
    Given a log whose "last_card" counter is "ff"
    When I add a decision with two options and a recommendation
    Then the card id is "D-0100"

  @R-DL-003
  Scenario: A card id is never reused
    Given a log with the cards "D-01" and "D-02"
    When I close "D-02" as withdrawn and add a new card
    Then the new card id is "D-03"

  @R-DL-003
  Scenario: A decision holds options, a recommendation, and a status
    Given an initialized log
    When I add a decision with the options "red" and "blue" and the recommendation "B" with a reason
    Then the card holds the options "A" and "B"
    And the card holds a recommendation and the status "open"

  @R-DL-003
  Scenario: Option letters are assigned in order
    Given an initialized log
    When I add a decision with three options
    Then the options are keyed "A", "B", and "C" in order

  @R-DL-003
  Scenario: An answer holds the operator's verbatim quote as evidence
    Given an open decision
    When I answer it with the option "B" and the evidence quote "go with blue"
    Then the card status is "answered"
    And the answer holds the quote "go with blue" with where and when

  @R-DL-003
  Scenario: A decision with one option is a usage error
    Given an initialized log
    When I add a decision with one option
    Then the command is a usage error

  @R-DL-003
  Scenario: A decision without a recommendation is a usage error
    Given an initialized log
    When I add a decision with two options and no recommendation
    Then the command is a usage error

  @R-DL-003
  Scenario: A question needs an owner and a context
    Given an initialized log
    When I add a question with no owner
    Then the command is a usage error

  @R-DL-003
  Scenario: A question is added with an owner and a context
    Given an initialized log
    When I add a question with an owner and a context
    Then the card has the type "question" and the status "open"

  @R-DL-003
  Scenario: A decision may hold at most 26 options
    Given an initialized log
    When I add a decision with 27 options
    Then the command is a usage error

  @R-DL-003
  Scenario: A recommendation must name an existing option
    Given an initialized log
    When I add a decision with two options and the recommendation "C"
    Then the command is a usage error

  @R-DL-003
  Scenario: An answer needs an option or a note
    Given an open decision
    When I answer it with an evidence quote and neither an option nor a note
    Then the command is a usage error

  @R-DL-003
  Scenario: A retried add changes nothing
    Given an open decision added a moment ago
    When I add the same type, question, and options again
    Then the report says "created" is false and names the existing card id
    And the log holds one card

  @R-DL-003
  Scenario: An option reference with a letter prefix resolves to the letter
    Given an open decision with the options "red" and "blue"
    When I answer it with the option "(b)"
    Then the answer names the option "B"

  @R-DL-003
  Scenario: A text equal to an option's text names that option
    Given an open decision with the options "red" and "blue"
    When I answer it with the option " BLUE "
    Then the answer names the option "B"

  @R-DL-003
  Scenario: A letter the card lacks is a usage error and adds no option
    Given an open decision with the options "red" and "blue"
    When I answer it with the option "D"
    Then the command is a usage error that lists the options
    And the card still holds two options

  @R-DL-003
  Scenario: An answer with a new option text adds an option
    Given an open decision with the options "red" and "blue"
    When I answer it with the option text "green" and no option
    Then the card holds the option "C" with the text "green"
    And the answer names the option "C"

  @R-DL-003
  Scenario: The answer to an answered card is refused
    Given an answered decision
    When I answer it again
    Then the error is "transition_refused"

  @R-DL-003
  Scenario: A missing evidence quote on an answer is refused
    Given an open decision
    When I answer it with an option and no evidence quote
    Then the command is a usage error

  @R-DL-003
  Scenario: Evidence where uses a closed list of types
    Given an open decision
    When I answer it with the evidence location "somewhere"
    Then the command is a usage error that lists the types "session", "pane", "channel", "file", and "url"

  @R-DL-003
  Scenario: The evidence location defaults to the pane
    Given an open decision and the variable "HERDR_PANE_ID" set to "p1"
    When I answer it with no evidence location
    Then the evidence location is "pane:p1"
    And the report carries a note about the default

  @R-DL-003
  Scenario: A missing evidence location with no pane is a usage error
    Given an open decision and the variable "HERDR_PANE_ID" unset
    When I answer it with no evidence location
    Then the command is a usage error

  @R-DL-003
  Scenario: A ruling id is assigned only to an operator ruling
    Given an open decision
    When I answer it with an option and an evidence quote
    Then the answer holds a ruling id of the form "U-" and a hex pair
    And "last_ruling" counted one more

  @R-DL-004
  Scenario: A card holds no silent default
    Given an open decision
    When I show the card
    Then the card has no default, default deadline, or applied-default field

  @R-DL-004
  Scenario: An agent that acts on its own ruling uses interim
    Given an open decision
    When an agent sets the status "interim" with an option and a reason
    Then the card holds an "interim" record with the option, the reason, who applied it, and the time

  @R-DL-004
  Scenario: Archive sets a dated field on a resolved card
    Given an answered card
    When I archive it
    Then the card holds "archived_at" with a timestamp

  @R-DL-004
  Scenario: A card that was never archived has no archived_at
    Given an answered card
    When I show the card
    Then the card has no "archived_at"

  @R-DL-004
  Scenario: Archive refuses an unresolved card
    Given an open decision
    When I archive it
    Then the report holds an error record that names the status "open"
    And the card has no "archived_at"

  @R-DL-004
  Scenario: Archive refuses a card that is already archived
    Given an archived card
    When I archive it by name
    Then the report holds an error record for that card

  @R-DL-004
  Scenario: Archive with no ids archives every resolved card
    Given one open decision and two answered cards
    When I archive with no ids
    Then both answered cards hold "archived_at"
    And the open decision does not

  @R-DL-004
  Scenario: Archived cards can be filtered
    Given one archived card and one unarchived answered card
    When I list the answered cards that are not archived
    Then only the unarchived card is listed

  @R-DL-006
  Scenario: A new card is open
    Given an initialized log
    When I add a decision with two options and a recommendation
    Then the card status is "open"
    And the history holds one entry with the status "open"

  @R-DL-006
  Scenario: An open card may move to interim
    Given an open decision
    When I set the status "interim" with an option and a reason
    Then the status is "interim"
    And a history entry is appended

  @R-DL-006
  Scenario: Interim needs an option and a reason
    Given an open decision
    When I set the status "interim" with no option
    Then the command is a usage error

  @R-DL-006
  Scenario: An interim card is listed as open
    Given a decision in the status "interim"
    When I list cards with the default filters
    Then the card is listed

  @R-DL-006
  Scenario: An answer to an interim card needs an interim result
    Given a decision in the status "interim"
    When I answer it with no interim result
    Then the command is a usage error

  @R-DL-006
  Scenario: An answer that confirms an interim keeps it as audit
    Given a decision in the status "interim"
    When I answer it with the interim result "confirms"
    Then the card is "answered"
    And the card still holds its "interim" record

  @R-DL-006
  Scenario: A deferred card carries a revisit time
    Given an open decision
    When I set the status "deferred" with a revisit time in the future
    Then the card holds "revisit_at"

  @R-DL-006
  Scenario: Deferred needs a revisit time
    Given an open decision
    When I set the status "deferred" with no revisit time
    Then the command is a usage error

  @R-DL-006
  Scenario: Moving out of deferred clears the revisit time
    Given a deferred card
    When I set the status back to "open"
    Then the card has no "revisit_at"
    And the report carries a normalized note with the step "derived"

  @R-DL-006
  Scenario: A revisit time with another status is a usage error
    Given an open decision
    When I set the status "open" with a revisit time
    Then the command is a usage error

  @R-DL-006
  Scenario: A deferred card is hidden until its revisit time passes
    Given a deferred card whose revisit time is in the future
    When I list cards with the default filters
    Then the card is not listed

  @R-DL-006
  Scenario: A deferred card past its revisit time is listed as open and due
    Given a deferred card whose revisit time has passed
    When I list cards with the default filters
    Then the card is listed with "due" true

  @R-DL-006
  Scenario: A deferred card past its revisit time is not moved by time
    Given a deferred card whose revisit time has passed
    When I show the card
    Then the status is still "deferred"

  @R-DL-006
  Scenario: Answered is final
    Given an answered decision
    When I set the status "open"
    Then the error is "transition_refused"
    And the exit code is 10

  @R-DL-006
  Scenario: No switch reopens an answered card
    Given an answered decision
    When I set the status "open" with the switch "--owner-reopens"
    Then the command is a usage error

  @R-DL-006
  Scenario: A withdrawn card cannot be answered
    Given a withdrawn decision
    When I answer it
    Then the error is "transition_refused"

  @R-DL-006
  Scenario: Close withdraws an unresolved card by default
    Given an open decision
    When I close it with a reason
    Then the status is "withdrawn"
    And the card holds a closing note and time

  @R-DL-006
  Scenario: Close as superseded needs a replacement
    Given two open decisions
    When I close the first as "superseded" with no replacement
    Then the command is a usage error

  @R-DL-006
  Scenario: Close as superseded names the replacement
    Given two open decisions
    When I close the first as "superseded" replaced by the second
    Then the first card holds "closed.replaced_by" naming the second

  @R-DL-006
  Scenario: A replacement is refused with withdrawn
    Given two open decisions
    When I close the first as "withdrawn" replaced by the second
    Then the command is a usage error

  @R-DL-006
  Scenario: Close refuses a resolved card
    Given an answered decision
    When I close it with a reason
    Then the error is "transition_refused"

  @R-DL-006
  Scenario: Check tells an open card from an answered one
    Given an open decision and an answered decision
    When I check each of them
    Then the first result is "open" with the exit code 0
    And the second result is "answered" with the exit code 0

  @R-DL-006
  Scenario: Check tells a closed card from an answered one
    Given a withdrawn decision
    When I check it
    Then the result is "closed_without_answer" with the exit code 0

  @R-DL-006
  Scenario: Check on an unknown card is an error
    Given an initialized log
    When I check the card "D-99"
    Then the error is "card_missing"
    And the exit code is 1

  @R-DL-006
  Scenario: Check on a missing file is a failed check and not a result
    Given a log path where no file exists
    When I check a card
    Then the report holds an error record
    And the exit code is 1

  @R-DL-006
  Scenario: A fresh interim card reads as open
    Given a decision in the status "interim" set a moment ago
    When I check it
    Then the result is "open" with the exit code 0

  @R-DL-006
  Scenario: A stale interim card is flagged
    Given a decision in the status "interim" older than the interim age limit
    When I check it
    Then the result is "interim_stale" with the exit code 1

  @R-DL-006
  Scenario: The interim age limit defaults to 604800 seconds
    Given a decision in the status "interim" set 604801 seconds ago
    When I check it with no age limit given
    Then the result is "interim_stale"

  @R-DL-006
  Scenario: Supersession links the old and the new cards
    Given two answered decisions
    When I add a new decision that supersedes both
    Then each old card is "superseded" and names the new card in "closed.replaced_by"
    And the new card holds "supersedes" naming both

  @R-DL-007
  Scenario: Check flags a deferred card that is past its revisit time
    Given a deferred card whose revisit time has passed
    When I check it
    Then the result is "deferred_due" with the exit code 1

  @R-DL-007
  Scenario: A deferred card not yet due reads as open
    Given a deferred card whose revisit time is in the future
    When I check it
    Then the result is "open" with the exit code 0

  @R-DL-007
  Scenario: The due filter lists only deferred cards past their revisit time
    Given a deferred card past its revisit time and a deferred card not yet due
    When I list cards with the due filter
    Then only the card past its revisit time is listed

  @R-DL-007
  Scenario: An evidence time more than 5 minutes ahead is refused
    Given an open decision
    When I answer it with an evidence time 10 minutes in the future
    Then the command is a usage error

  @R-DL-007
  Scenario: An evidence time within 5 minutes ahead is accepted
    Given an open decision
    When I answer it with an evidence time 2 minutes in the future
    Then the answer is recorded

  @R-DL-008
  Scenario: Init creates a log with a title
    Given a log path
    When I run init with a title
    Then the file holds the kind "agent-fleet-decision-log" and the title

  @R-DL-008
  Scenario: Add defaults the type to decision
    Given an initialized log
    When I add a card with two options and a recommendation and no type
    Then the card type is "decision"

  @R-DL-008
  Scenario: Add reports the card id and created true
    Given an initialized log
    When I add a decision
    Then the report holds the card id and "created" true

  @R-DL-008
  Scenario: Add with a key that an unresolved card holds changes nothing
    Given an open card that holds the key "k1"
    When I add a card with the key "k1"
    Then the report says "created" is false and names the holder
    And the log holds one card

  @R-DL-008
  Scenario: A key on a resolved card does not block a new card
    Given an answered card that holds the key "k1"
    When I add a card with the key "k1"
    Then a new card is created

  @R-DL-008
  Scenario: Close by key closes every unresolved holder
    Given two open cards that hold the key "k1"
    When I close by the key "k1" with a reason
    Then both cards are "withdrawn"

  @R-DL-008
  Scenario: Close by key with no holder succeeds
    Given an initialized log
    When I close by the key "none" with a reason
    Then the exit code is 0

  @R-DL-008
  Scenario: Close by key cannot combine with a status
    Given an open card that holds the key "k1"
    When I close by the key "k1" with the status "superseded"
    Then the command is a usage error

  @R-DL-008
  Scenario: Promote turns an open question into a decision once
    Given an open question with two options and a recommendation
    When I promote it
    Then the card type is "decision"
    And the card keeps its id, context, owner, and options

  @R-DL-008
  Scenario: Promote refuses a card that is already a decision
    Given an open decision
    When I promote it
    Then the command is refused

  @R-DL-008
  Scenario: List shows open cards by default
    Given one open decision and one answered decision
    When I list cards with the default filters
    Then only the open decision is listed

  @R-DL-008
  Scenario: List with the status all shows every card
    Given one open decision and one answered decision
    When I list cards with the status "all"
    Then both are listed

  @R-DL-008
  Scenario: List summaries hold the standard fields
    Given one answered decision
    When I list cards with the status "answered"
    Then the summary holds the id, type, owner, status, question, changed time, archived flag, quote, and ruling

  @R-DL-008
  Scenario: List searches question text
    Given a decision about "database engine" and a decision about "colours"
    When I list cards with the status "all" and the search "database"
    Then only the database decision is listed

  @R-DL-008
  Scenario: List filters by type
    Given one decision and one question
    When I list cards with the status "all" and the type "question"
    Then only the question is listed

  @R-DL-008
  Scenario: List filters by an inclusive time bound
    Given a card changed on "2026-01-10" and a card changed on "2026-01-20"
    When I list cards with the status "all" since "2026-01-15"
    Then only the later card is listed

  @R-DL-008
  Scenario: A bad since value is a usage error that lists the forms
    Given an initialized log
    When I list cards since "yesterdayish"
    Then the command is a usage error that lists the accepted forms

  @R-DL-008
  Scenario: Show prints the whole card and the cards that follow it
    Given a card "D-01" and a card that follows it
    When I show "D-01"
    Then the whole card is printed
    And the following card is listed

  @R-DL-008
  Scenario: An unknown card id is a general error
    Given an initialized log
    When I show the card "D-99"
    Then the error is "general_error"
    And the exit code is 1

  @R-DL-008
  Scenario: A ruling id where a card id is needed is a usage error
    Given an initialized log
    When I answer the id "U-01"
    Then the command is a usage error

  @R-DL-008
  Scenario: A short form of the answer is read as an option
    Given an open decision with two options
    When I run answer with the card id, the letter "B", and an evidence quote
    Then the answer names the option "B"

  @R-DL-008
  Scenario: A synonym switch is accepted
    Given an open decision with two options
    When I answer it with "--choice" in place of "--option" and "--quote" in place of "--evidence"
    Then the answer is recorded as with the main switches

  @R-DL-008
  Scenario: A card id is folded to its standard form
    Given a card "D-0f"
    When I show "d-0F"
    Then the card "D-0f" is printed

  @R-DL-010
  Scenario: A ruling card is recorded directly with its statement and quote
    Given an initialized log
    When I add the ruling "Use tabs" with the evidence quote "tabs everywhere"
    Then the card has the type "ruling" and the status "answered"
    And the card holds the statement "Use tabs" and the evidence quote "tabs everywhere"
    And the card holds a ruling id

  @R-DL-010
  Scenario: A ruling card may hold a scope and tags
    Given an initialized log
    When I add a ruling with a scope and two tags
    Then the card holds the scope and the tags

  @R-DL-010
  Scenario: A ruling without evidence is a usage error
    Given an initialized log
    When I add a ruling with no evidence quote
    Then the command is a usage error

  @R-DL-010
  Scenario: A ruling with an empty evidence quote is a usage error
    Given an initialized log
    When I add a ruling with an empty evidence quote
    Then the command is a usage error

  @R-DL-010
  Scenario: A ruling takes no options, recommendation, owner, or context
    Given an initialized log
    When I add a ruling with an option
    Then the command is a usage error

  @R-DL-010
  Scenario: The first ruling id is U-01 and is cited with the log identifier
    Given an initialized log with the identifier "alpha"
    When I add a ruling
    Then the ruling id is "U-01"
    And the citation "alpha:U-01" shows the card

  @R-DL-010
  Scenario: Ruling ids come from their own counter
    Given a log with one decision and one answered ruling
    When I add a ruling
    Then its ruling id follows the last ruling id and not the card id

  @R-DL-010
  Scenario: A ruling is changed only by supersession
    Given a ruling card
    When I add a new ruling that supersedes it
    Then the old ruling is "superseded"
    And it keeps its ruling id and its evidence

  @R-DL-010
  Scenario: A ruling cannot be closed or answered
    Given a ruling card
    When I close it with a reason
    Then the error is "transition_refused"

  @R-DL-010
  Scenario: A superseded card keeps its answer and ruling id
    Given an answered decision with a ruling id
    When I add a decision that supersedes it
    Then the old card still holds its answer and its ruling id

  @R-DL-010
  Scenario: Supersede refuses the whole command when a card is not answered
    Given one answered decision and one open decision
    When I add a decision that supersedes both
    Then the error is "transition_refused"
    And nothing is written

  @R-DL-010
  Scenario: List by ruling matches answered cards and direct rulings alike
    Given an answered decision with the ruling id "U-01" and a direct ruling "U-02"
    When I list cards with the ruling "U-01" and then "U-02"
    Then each list holds the one card with that ruling id

  @R-DL-010
  Scenario: The ruling summary holds its statement, scope, tags, quote, and ruling id
    Given a direct ruling with a scope and tags
    When I list cards with its ruling id
    Then the summary holds the statement, scope, tags, quote, and ruling id

  @R-DL-010
  Scenario: Export prints answered-card rulings and direct rulings together in id order
    Given an answered decision with the ruling id "U-02" and a direct ruling "U-01"
    When I export the rulings as Markdown
    Then the output is titled "Rulings"
    And "U-01" is listed before "U-02"
    And each entry holds its citation, the quote, and its status

  @R-DL-010
  Scenario: A question answer is a ruling only when the operator is quoted
    Given an open question
    When I answer it with the operator switch, a note, and an evidence quote
    Then the answer holds a ruling id

  @R-DL-010
  Scenario: A question answer without the operator switch holds no ruling id
    Given an open question
    When I answer it with a note and an evidence quote and no operator switch
    Then the answer holds no ruling id

  @R-DL-009
  Scenario: The log holds the operator's provenance for a ruling
    Given an answered decision
    When I show the card
    Then the card holds the verbatim quote, where it was said, and when

  @R-DL-010
  Scenario: A ruling is cited by log identifier and id
    Given an answered decision with the ruling id "U-01" in the log "alpha"
    When I show the citation "alpha:U-01"
    Then the answered card is printed with its quote

  @R-DL-011
  Scenario: A card may name the card it came out of
    Given a card "D-01"
    When I add a card that follows "D-01"
    Then the new card holds "follows" naming "D-01"
    And showing "D-01" lists the new card

  @R-DL-011
  Scenario: A card with a non-empty blocks list is blocking
    Given an initialized log
    When I add a card that blocks the scope "fleet:alpha"
    Then the card holds a non-empty "blocks" list

  @R-DL-011
  Scenario: A card with no blocks is not blocking
    Given an initialized log
    When I add a card with no blocks
    Then the card holds no "blocks"

  @R-DL-011
  Scenario: A task block sets the task blocked
    Given a task "T-01"
    When I add a card that blocks the task "T-01"
    Then the task is "blocked" with a reason that cites the card

  @R-DL-011
  Scenario: A block on a task that does not exist is refused
    Given no task "T-99"
    When I add a card that blocks the task "T-99"
    Then the error code is general_error with exit 1 naming "T-99"
    And nothing is written
    And no card is added

  @R-DL-011
  Scenario: A block on a card that does not exist is refused
    Given no card "D-99"
    When I add a card that blocks the card "D-99"
    Then the error is "general_error"
    And the exit code is 1
    And no card is added

  @R-DL-011
  Scenario: A system block names a component
    Given an initialized log
    When I add a card that blocks the scope "system:monitor"
    Then the card holds the block "system:monitor"

  @R-DL-011
  Scenario: An unknown block type is refused with the candidates
    Given an initialized log
    When I add a card that blocks the type "bogus"
    Then the error is "unknown_ref_type" with the subject "bogus"
    And the candidates are the six known types

  @R-DL-012
  Scenario: Revise corrects the quote and keeps the status and ruling id
    Given an answered decision with the quote "go with blu"
    When I revise the answer with the quote "go with blue"
    Then the answer holds the quote "go with blue"
    And the status and the ruling id are unchanged

  @R-DL-012
  Scenario: Revise keeps the replaced values in revisions
    Given an answered decision with the quote "go with blu"
    When I revise the answer with the quote "go with blue"
    Then the card's "revisions" list holds the replaced answer with its time and recorder

  @R-DL-012
  Scenario: Revise may correct the option letter
    Given an answered decision with the option "A"
    When I revise the answer to the option "B"
    Then the answer names the option "B"
    And the revision list holds the option "A"

  @R-DL-012
  Scenario: Append adds the follow-on message to the note and the evidence
    Given an answered decision with the option "A", the note "Left." and one evidence entry
    When I append the operator's follow-on message "Also keep it fast." to the answer
    Then the note ends with "Also keep it fast." on a new line
    And the evidence list holds the first entry and a second entry whose quote is "Also keep it fast."
    And the option, the status, and the ruling id are unchanged
    And the card's "revisions" list holds the replaced answer

  @R-DL-012
  Scenario: Show prints the revisions
    Given an answered decision with one revision
    When I show the card
    Then the revisions are printed

  @R-DL-012
  Scenario: A decision changes only by supersession
    Given an answered decision
    When I add a decision that supersedes it
    Then the old card is "superseded" with "closed.replaced_by" naming the new card
    And the new card holds "supersedes" naming the old card
