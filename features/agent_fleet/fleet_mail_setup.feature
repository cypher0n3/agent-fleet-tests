Feature: Fleet, mail, kickoff, search, and setup
  As a captain or a worker in a fleet
  I want one skill for content delivery, kickoff, mail, search, rename, and setup
  So that agents coordinate through files and live state and every failure has one mechanism

  @R-FLEET-001
  Scenario: The fleet keeps no status mirror or cached pane map
    Given a fleet work root after a kickoff and a mail send
    When I list the files the tools created
    Then there is no fleet.yaml, roster file, or cached pane map

  @R-FLEET-001
  Scenario: Liveness is read from herdr each time and never cached
    Given a fleet with a fake herdr that lists one agent
    When I run kickoff twice and the agent list changes between the runs
    Then the second liveness section shows the changed list

  @R-FLEET-001
  Scenario: Repository checkouts are siblings under repos and never nested
    Given a fleet work root with declared checkouts
    When I run kickoff
    Then each repository is reported from a folder directly under repos

  @R-FLEET-001
  Scenario: Evergreen pool units are board tasks and not a file in the captain folder
    Given a fleet work root
    When I run kickoff as the captain
    Then no evergreen units file or decision queue file is created in the captain folder

  @R-FLEET-001
  Scenario: Each agent has its own home folder
    Given a fleet whose agents map holds two agents
    When I run the setup check
    Then each agent is checked for its own folder under agents

  @R-FLEET-002
  Scenario: The skill instruction file covers the fleet lifecycle topics
    Given the agent-fleet skill folder
    When I read its skill instructions
    Then they cover setup, launch and relaunch, the monitor daemon, the captain wake procedure, kickoff, task tracking, the decision queue, multiple harnesses, multi-repo fleets, and the quartermaster

  @R-FLEET-003
  Scenario: A short message goes inline
    Given a sender and a recipient with a home
    When the sender sends a message of 2000 characters or fewer through safe send
    Then the recipient's pane receives the message inline
    And no inbox file is written

  @R-FLEET-003
  Scenario: A long message goes to the recipient's inbox with a pointer
    Given a sender and a recipient with a verified home
    When the sender sends a message of more than 2000 characters
    Then a message file holding the whole text is written in the recipient's inbox
    And the recipient pane receives a REPORT pointer to that path in place of the content

  @R-FLEET-003
  Scenario: Content is never truncated
    Given a sender and a recipient with a verified home
    When the sender sends a message of 5000 characters
    Then the inbox file holds all 5000 characters

  @R-FLEET-003
  Scenario: A one-line-only path turns line breaks into a separator and reports the fix
    Given a delivery path that accepts one line only
    When a short message with two lines is sent
    Then the line break becomes " / " in the delivered text
    And the result reports the fix
    And all the text is kept

  @R-FLEET-003
  Scenario: The pointer goes to the recipient's verified home and not the sender's
    Given a sender in one work area and a recipient whose verified home is in another
    When a long message is sent
    Then the file is written in the recipient's inbox

  @R-FLEET-003
  Scenario: A failed notification stays visibly pending
    Given a long message whose pointer notification fails
    When the send completes
    Then the file is still in the inbox
    And the result reports the notification as pending or failed

  @R-FLEET-003
  Scenario: The standard header names the sender, role, pane, and not operator
    Given a sender named worker in the fleet main with the role builder in pane 1-2
    When the sender sends a short message
    Then the delivered text starts "[agent worker@main (builder)@1-2, not operator] "

  @R-FLEET-003
  Scenario: The reply switch adds reply wanted to the header
    Given a sender in a pane
    When the sender sends a short message with --reply
    Then the header ends with ", reply wanted]" before the message text

  @R-FLEET-003
  Scenario: A sender outside a pane shows ext in place of the pane id
    Given a sender outside any pane
    When the sender sends a short message
    Then the header holds "@ext" in place of the pane id

  @R-FLEET-004
  Scenario: Dispatch sends the task as a plain TASK prompt
    Given a captain, an idle worker, and a pending task
    When the captain dispatches the task with fleet-dispatch
    Then the worker receives a prompt that starts "TASK:"
    And the task is started for the worker

  @R-FLEET-004
  Scenario: Dispatch with goal sends the harness goal command when the harness supports goals
    Given an idle worker whose harness supports goals
    When the captain dispatches a task with --goal
    Then the worker receives the harness's goal command followed by the task text

  @R-FLEET-004
  Scenario: Every brief requires a report back
    Given a captain and an idle worker
    When the captain dispatches a task
    Then the prompt asks for artifact paths or commit hashes with evidence

  @R-FLEET-005
  Scenario: Kickoff prints YAML from the agent's own folder
    Given an agent folder in a fleet work root
    When I run kickoff from that folder
    Then the output is one YAML document

  @R-FLEET-005
  Scenario: Kickoff repairs only the missing inbox folders of a known agent's home
    Given a known agent whose home has no inbox folder
    When I run kickoff
    Then the inbox folders are created
    And nothing else in the work root is changed

  @R-FLEET-005
  Scenario: Kickoff exits 1 when a section failed and still prints the YAML
    Given a fleet whose board file is unreadable
    When I run kickoff
    Then the exit code is 1
    And the YAML is printed with an errors list naming the section

  @R-FLEET-005
  Scenario: The work root comes from AGENT_WORK_ROOT or is found by looking upward
    Given a work root and an agent folder inside it
    When I run kickoff from the agent folder with and without AGENT_WORK_ROOT set
    Then both runs report the same work root

  @R-FLEET-005
  Scenario: A removed legacy kinds file is refused with the migration diagnostic
    Given a fleet configuration that still holds the removed legacy kinds file
    When I run kickoff
    Then the output holds the migration diagnostic

  @R-FLEET-005
  Scenario: Liveness is skipped with a note outside herdr
    Given a shell outside herdr
    When I run kickoff
    Then the liveness section has status skipped and a reason

  @R-FLEET-006
  Scenario: Kickoff reports each declared repository
    Given a fleet that declares two checkouts under repos
    When I run kickoff
    Then the repos section holds an entry for each checkout with its git status and counts

  @R-FLEET-006
  Scenario: A task names the repositories it touches and a multi-repo task lands together
    Given a board and a fleet with two checkouts
    When I add a task with --repos for both and --lands-together
    Then the task holds both repos and lands_together true

  @R-FLEET-006
  Scenario: A meta fleet takes its children from the submodule file
    Given a meta work root whose submodule file lists two children
    When I run kickoff
    Then the repos section lists those two children

  @R-FLEET-007
  Scenario: Search covers decision logs, work logs, boards, and inboxes together
    Given a fleet whose decision log, work log, board, and inbox each hold the word "rollout"
    When I run fleet search for rollout
    Then the hits hold one hit from each of the four sources

  @R-FLEET-007
  Scenario: Search writes nothing
    Given a fleet with a decision log, a work log, a board, and an inbox
    When I run fleet search for a word
    Then no file in the fleet changed

  @R-FLEET-007
  Scenario: A hit from a title ranks above a hit in the body
    Given one work log entry with the word in its title and another with the word only in its body
    When I run fleet search for the word
    Then the title hit ranks before the body hit

  @R-FLEET-007
  Scenario: An open item ranks above an equal closed item
    Given two tasks that match equally and one is done
    When I run fleet search for the word
    Then the open task ranks first

  @R-FLEET-007
  Scenario: The source switch narrows the search
    Given a fleet with the word in a work log and in a board
    When I run fleet search with --source worklog
    Then every hit has the source worklog

  @R-FLEET-007
  Scenario: An unknown source is a usage error
    Given a fleet
    When I run fleet search with --source nosuchsource
    Then the exit code is 2

  @R-FLEET-007
  Scenario: A search with no pattern is a usage error
    Given a fleet
    When I run fleet search with no pattern
    Then the exit code is 2

  @R-FLEET-007
  Scenario: An invalid pattern is named in the usage error
    Given a fleet
    When I run fleet search for the pattern "("
    Then the exit code is 2
    And the error names the pattern

  @R-FLEET-007
  Scenario: An unreadable source file is a problem and the search continues
    Given a fleet whose board file is not valid YAML and whose work log holds a match
    When I run fleet search for the match
    Then the problems list names the board path
    And the work log hit is still returned
    And the exit code is 1

  @R-FLEET-007
  Scenario: An unknown fleet is an error that lists the known fleets
    Given a host with known fleets in fleets.yaml
    When I run fleet search with --fleet nosuchfleet
    Then the error lists the known fleets

  @R-FLEET-007
  Scenario: Limit cuts the hits and reports the cut count
    Given a fleet with five matching items
    When I run fleet search with --limit 2
    Then the hits hold two items
    And left_out is 3

  @R-FLEET-007
  Scenario: Invert match returns the items with no match and ranks them last
    Given a fleet with one matching item and one that does not match
    When I run fleet search with -v for the word
    Then the item with no match is returned

  @R-FLEET-010
  Scenario: Search prints one YAML mapping with the fixed keys
    Given a fleet with a matching item
    When I run fleet search for the word
    Then the output is one YAML document
    And it holds problems, fleets, sources, patterns, hits, and left_out

  @R-FLEET-010
  Scenario: Each hit holds its fleet, source, file, id, and matched lines
    Given a fleet with a matching work log entry
    When I run fleet search for the word
    Then the hit holds fleet, source, file, id, matches, matched_in, matched_lines, and card

  @R-FLEET-010
  Scenario: The list switch prints source and id strings in rank order
    Given a fleet with two matching items from different sources
    When I run fleet search with -l
    Then hits is a list of source:id strings in rank order

  @R-FLEET-010
  Scenario: The count switch prints counts and is not combinable with the list switch
    Given a fleet with matching items
    When I run fleet search with -c and then with -c and -l
    Then the first output holds counts
    And the second call is a usage error

  @R-FLEET-010
  Scenario: Output over 200 lines is saved to a file
    Given a fleet with many matching items
    When I run fleet search for the word
    Then the output holds a saved_to field with the path of the saved file

  @R-FLEET-011
  Scenario: Kickoff sections print in the fixed order
    Given a non-standalone fleet whose decision log file is missing and a captain agent folder
    When I run kickoff as the captain
    Then the sections appear in the order kickoff, liveness, todos, inbox, rules, repos, instructions, relays, evergreen, decision_log, done, summary

  @R-FLEET-011
  Scenario: The evergreen section appears only for a captain of a non-standalone fleet
    Given a non-standalone fleet and a worker agent folder
    When I run kickoff as the worker
    Then the output has no evergreen section

  @R-FLEET-011
  Scenario: The decision log section appears only when the decision log file is missing
    Given a fleet work root with no decision log file
    When I run kickoff
    Then the output has a decision_log section

  @R-FLEET-011
  Scenario: The summary counts open tasks, unread messages, and error records
    Given a fleet with two open tasks and one unread message
    When I run kickoff
    Then the summary holds 2 open tasks and 1 unread message and 0 errors

  @R-FLEET-008
  Scenario: A dry run builds the plan and changes nothing
    Given a stopped fleet named alpha with a state folder and a fleets.yaml entry
    When I run fleet rename alpha beta with --dry-run
    Then the result is planned
    And the state folder and the fleets.yaml key still hold the old name

  @R-FLEET-008
  Scenario: A rename moves the state folder and the fleets.yaml key
    Given a stopped fleet named alpha with a state folder and a fleets.yaml entry
    When I run fleet rename alpha beta
    Then the state folder is named beta
    And the fleets.yaml key is beta with the same folder value
    And the result is renamed

  @R-FLEET-008
  Scenario: A rename changes the fleet key and relay keys in the configuration
    Given a stopped fleet alpha whose configuration holds a fleet key alpha and a relay key worker@alpha
    When I run fleet rename alpha beta
    Then the fleet key is beta and the relay key is worker@beta

  @R-FLEET-008
  Scenario: Decision logs, work logs, tasks, and messages keep their old addresses
    Given a stopped fleet alpha whose work log holds an entry that names alpha
    When I run fleet rename alpha beta
    Then the work log entry still names alpha

  @R-FLEET-008
  Scenario: A rename refuses when the new name is already used
    Given a stopped fleet alpha and a state folder named beta
    When I run fleet rename alpha beta
    Then the rename is refused
    And nothing is changed

  @R-FLEET-008
  Scenario: A rename refuses when the names are equal or fail the name rule
    Given a stopped fleet alpha
    When I run fleet rename alpha alpha and then fleet rename alpha "bad name"
    Then both calls are refused
    And nothing is changed

  @R-FLEET-008
  Scenario: A rename refuses when herdr lists a live agent of the fleet
    Given a fleet alpha with a live agent in herdr
    When I run fleet rename alpha beta
    Then the rename is refused
    And nothing is changed

  @R-FLEET-008
  Scenario: A rename refuses when herdr cannot be read
    Given a fleet alpha and a herdr that fails to answer
    When I run fleet rename alpha beta
    Then the rename is refused
    And nothing is changed

  @R-FLEET-008
  Scenario: A rename refuses when a service unit of the fleet is active
    Given a fleet alpha whose monitor unit is reported active
    When I run fleet rename alpha beta
    Then the error names the unit and its stop command
    And nothing is changed

  @R-FLEET-008
  Scenario: A rename never starts or stops a unit
    Given a stopped fleet alpha
    When I run fleet rename alpha beta
    Then no unit is installed, enabled, disabled, started, or stopped

  @R-FLEET-008
  Scenario: A failed step stops with a partial result and the finish and undo commands
    Given a stopped fleet alpha and a step that fails midway
    When I run fleet rename alpha beta
    Then the result is partial and the exit code is 1
    And the output holds done, remaining, finish, and undo

  @R-FLEET-008
  Scenario: Running the same rename again finishes it and changes nothing more
    Given a fleet alpha renamed in full
    When I run fleet rename alpha beta again
    Then no further change is made

  @R-FLEET-008
  Scenario: While a rename record exists only its two names are accepted
    Given a partial rename of alpha to beta
    When I run fleet rename alpha gamma
    Then the rename is refused

  @R-FLEET-008
  Scenario: Renaming back undoes a partial rename
    Given a partial rename of alpha to beta
    When I run fleet rename beta alpha
    Then the places named beta are named alpha again

  @R-FLEET-008
  Scenario: A finished rename removes its record and logs a complete step last
    Given a stopped fleet alpha
    When I run fleet rename alpha beta
    Then the rename record file is gone after the last step
    And the system log holds a complete step as its last line

  @R-FLEET-008
  Scenario: A rename lists the by-hand steps
    Given a stopped fleet alpha
    When I run fleet rename alpha beta
    Then the output holds by_hand
    And the by_hand list names the commands that disable the old unit and enable and start the new one

  @R-FLEET-008
  Scenario: A rename moves the budget records of the fleet to the new name
    Given a stopped fleet alpha with an active budget record scoped to alpha
    When I run fleet rename alpha beta
    Then a record scoped to beta with the same source and set_by is active
    And the old record is ended with a superseding record

  @R-FLEET-008
  Scenario: A rename moves the launchd job file name and label
    Given a stopped fleet alpha with a launchd job file for alpha
    When I run fleet rename alpha beta
    Then the job file is named for beta
    And its label names beta

  @R-MAIL-001
  Scenario: Send writes a message to the recipient's inbox
    Given a sender and a recipient agent with a home
    When the sender sends the text "hello" to the recipient
    Then the recipient inbox holds one message file
    And the output holds the id and the path

  @R-MAIL-001
  Scenario: List shows unread messages oldest first
    Given a recipient inbox with two unread messages
    When I run list for the recipient
    Then the items come out oldest first
    And each item holds id, from, sent, subject, state, and path

  @R-MAIL-001
  Scenario: Read prints the whole message and moves it to read
    Given a recipient inbox with one unread message
    When I run read with its id
    Then the output holds the message text without front matter
    And the message file is in the read folder

  @R-MAIL-001
  Scenario: Drain prints unread messages oldest first and moves each to read
    Given a recipient inbox with three unread messages
    When I run drain
    Then the three messages are printed oldest first
    And all three files are in the read folder

  @R-MAIL-001
  Scenario: Drain limit leaves the rest unread and reports the count
    Given a recipient inbox with three unread messages
    When I run drain with --limit 2
    Then two messages are moved
    And the output holds remaining_unread 1

  @R-MAIL-001
  Scenario: A drain limit below 1 is refused
    Given a recipient inbox with one unread message
    When I run drain with --limit 0
    Then the call is refused
    And the message is still unread

  @R-MAIL-001
  Scenario: Delete moves a message to read and force removes it
    Given a recipient inbox with two unread messages
    When I delete one without --force and the other with --force
    Then the first is in the read folder
    And the second no longer exists
    And the outcomes are moved and removed

  @R-MAIL-001
  Scenario: Deleting an already read message leaves it and says so
    Given a recipient inbox whose only message is in the read folder
    When I delete that message
    Then the outcome is already_read
    And the file is still in the read folder

  @R-MAIL-001
  Scenario: An id found nowhere is message_not_found with candidates
    Given a recipient inbox with one message
    When I run read with an id that matches nothing
    Then the error code is message_not_found with exit 1

  @R-MAIL-001
  Scenario: A leading part of an id matches one message
    Given a recipient inbox with one message
    When I run read with a unique leading part of its id
    Then that message is read

  @R-MAIL-001
  Scenario: An ambiguous leading part lists the matches
    Given a recipient inbox with two messages whose ids share a leading part
    When I run read with that leading part
    Then the error lists both matching ids

  @R-MAIL-001
  Scenario: Send takes exactly one of text and file
    Given a sender and a recipient
    When the sender sends with both --text and --file
    Then the call is refused
    And no message is written

  @R-MAIL-001
  Scenario: An empty message is refused
    Given a sender and a recipient
    When the sender sends an empty text
    Then the call is refused
    And no message is written

  @R-MAIL-001
  Scenario: A dry run sends nothing
    Given a sender and a recipient
    When the sender sends with --dry-run
    Then no message file is written

  @R-MAIL-001
  Scenario: Several messages can be sent from one input document
    Given a sender and two recipients
    When the sender sends from a YAML input holding two send items
    Then each recipient inbox holds one message

  @R-MAIL-001
  Scenario: An inbox in the old file name form is an old-format error
    Given an inbox with a file named in the old date-sender-topic form
    When I run list
    Then the exit code is 11
    And the error names the file and the migrate remedy

  @R-MAIL-002
  Scenario: An agent name matches ignoring case with a note
    Given an agent whose map key is worker
    When I send a message to Worker
    Then the message is written in the inbox of worker
    And the output holds a normalized note

  @R-MAIL-002
  Scenario: An unmatched name is refused and nothing is created
    Given a fleet with the agent worker
    When I send a message to nobody
    Then the call is refused
    And no folder or file is created

  @R-MAIL-002
  Scenario: A lane name is not an address and its agents are listed
    Given a lane with two peers
    When I send a message to the lane name
    Then the error says a lane is not an address
    And the candidates list the lane's agents

  @R-MAIL-002
  Scenario: Missing inbox paths of an existing home are created with notes
    Given an agent with a home that has no inbox, read folder, or ignore file
    When I send a message to that agent
    Then the inbox, the read folder, and the ignore file exist
    And the output holds a created note for each

  @R-MAIL-002
  Scenario: A missing home is refused and names the setup check
    Given an agent in the map whose home folder does not exist
    When I send a message to that agent
    Then the call is refused as retryable
    And the remedy names the setup check
    And no home folder is created

  @R-MAIL-002
  Scenario: The names fleet-monitor and operator are reserved
    Given a fleet map
    When I try to use a name that starts with operator as a sender or a recipient
    Then the call is refused

  @R-MAIL-002
  Scenario: Existing files of an inbox stay unchanged when the inbox gains what it lacks
    Given an inbox with a message and no ignore file
    When I send a message to that agent
    Then the ignore file is added with a note
    And the first message file is unchanged

  @R-MAIL-003
  Scenario: A message holds the sender, the time, and the optional subject
    Given a sender worker@main
    When the sender sends the text "hello" with the subject "Status"
    Then the message front matter holds from worker@main and a sent time and the subject
    And the front matter keys are in the order schema, kind, from, sent, subject

  @R-MAIL-003
  Scenario: The subject is omitted when not given
    Given a sender and a recipient
    When the sender sends a message with no subject
    Then the front matter holds no subject

  @R-MAIL-003
  Scenario: The message id is the time, the sender, and a slug of the title
    Given a sender worker and a subject "Build Failed: Part 2"
    When the sender sends a message
    Then the file name holds the sender name and the slug build-failed-part-2

  @R-MAIL-003
  Scenario: A slug of nothing is message
    Given a sender and a subject of only symbols
    When the sender sends a message
    Then the file name holds the slug message

  @R-MAIL-003
  Scenario: A slug is at most 40 characters
    Given a sender and a subject of 80 letters
    When the sender sends a message
    Then the slug in the file name has at most 40 characters

  @R-MAIL-003
  Scenario: Two messages in the same second get different names
    Given a sender and a recipient
    When the sender sends two messages with the same subject in one second
    Then the file names differ with a numeric suffix on the second

  @R-MAIL-003
  Scenario: Reading does not destroy the message
    Given a recipient inbox with one unread message
    When I read it
    Then the message file is in the read folder with its original content

  @R-MAIL-003
  Scenario: A written message is never changed afterward
    Given a recipient inbox with one message
    When I read, list, and delete other messages
    Then that message file content is unchanged

  @R-MAIL-003
  Scenario: A send has no switch for the sender
    Given a sender and a recipient
    When the sender sends with a --from switch
    Then the call is refused as a usage error

  @R-MAIL-003
  Scenario: A send with no derivable sender is a usage error naming the variable
    Given no agent name can be derived for the sender
    When the sender sends a message
    Then the exit code is 2
    And the error names AGENT_FLEET_AGENT

  @R-MAIL-003
  Scenario: A sender or id name with characters outside the allowed set is refused
    Given a recipient inbox
    When I read an id that holds a space
    Then the call is refused

  @R-MAIL-004
  Scenario: A reply carries the id of the message it answers
    Given a recipient inbox with a message
    When the recipient replies with --in-reply-to set to that message's id
    Then the reply front matter holds in_reply_to with that id

  @R-MAIL-004
  Scenario: A message that is not a reply holds no in_reply_to
    Given a sender and a recipient
    When the sender sends a message with no --in-reply-to
    Then the front matter holds no in_reply_to

  @R-MAIL-004
  Scenario: An in-reply-to value outside the id characters is refused
    Given a sender and a recipient
    When the sender sends with --in-reply-to "bad id!"
    Then the call is refused
    And no message is written

  @R-MAIL-005
  Scenario: A mail send also sends the recipient a notice that points to the file
    Given a sender, a recipient, and a fake herdr
    When the sender sends a message
    Then the recipient's pane receives the notice "REPORT: <path>"
    And the result holds the notice's send outcome

  @R-MAIL-005
  Scenario: A failed notice never undoes the write
    Given a sender, a recipient, and a herdr that refuses the notice
    When the sender sends a message
    Then the message file is in the inbox
    And the result reports the failed notice

  @R-MAIL-005
  Scenario: The notice is skipped for an envoy recipient
    Given a recipient whose role is envoy
    When the sender sends a message
    Then no notice is sent
    And the result says the notice was skipped

  @R-MAIL-005
  Scenario: The notify-envoy switch sends the notice to an envoy
    Given a recipient whose role is envoy
    When the sender sends a message with --notify-envoy
    Then the notice is sent

  @R-MAIL-006
  Scenario: No tool moves, removes, or tidies an inbox file on its own
    Given an inbox with unread and read messages and a wake file
    When I run list, kickoff, and search
    Then every file is in the same place with the same content

  @R-MAIL-006
  Scenario: Only read, drain, and delete move an item to read
    Given an inbox with one unread message
    When I run list
    Then the message is still unread
    And after I run read the message is in the read folder

  @R-MAIL-006
  Scenario: A wake file is read and deleted like a message
    Given an inbox with a wake file from fleet-monitor
    When I run list and then read the wake file
    Then the listing shows the wake with from, sent, and its id
    And the file is moved to the read folder by the read

  @R-MAIL-006
  Scenario: Anyone may read another agent's mail
    Given an inbox of agent worker and a caller who is another agent
    When the caller reads a message of worker with --agent worker
    Then the message is printed and moved to the read folder

  @R-MAIL-006
  Scenario: A name already in read gets a numeric suffix on a move
    Given an inbox with an unread message and a read message of the same name
    When I read the unread message
    Then both files exist in the read folder under different names

  @R-SETUP-001
  Scenario: The setup check reports every area
    Given a fleet work root with a configuration and a meta block
    When I run the setup check with --all
    Then the items cover each of the areas herdr, agent-clis, names, config, work-root, agent-homes, inboxes, task-board, decision-log, work-log, daemon, meta, envoy, agent-relaunch, and push

  @R-SETUP-001
  Scenario: The setup check changes nothing except the safe fixes
    Given a fleet work root with a configuration and nothing to fix
    When I run the setup check
    Then no file in the work root changed

  @R-SETUP-001
  Scenario: A dry run creates nothing and reports would_create notes
    Given a fleet work root whose agents folder lacks the ignore file
    When I run the setup check with --dry-run
    Then the ignore file is not created
    And the notes hold would_create

  @R-SETUP-001
  Scenario: Exit 0 when every item is present and right
    Given a fleet with every item present and right
    When I run the setup check
    Then the exit code is 0

  @R-SETUP-001
  Scenario: Exit 1 when steps remain
    Given a fleet with a missing envoy
    When I run the setup check
    Then the exit code is 1

  @R-SETUP-001
  Scenario: Exit 10 with no work root
    Given no work root
    When I run the setup check
    Then the error code is work_root_not_found with exit 10

  @R-SETUP-001
  Scenario: Several fleet entries with no fleet name is a usage error
    Given a fleets.yaml with two entries and no FLEET_MONITOR_FLEET
    When I run the setup check
    Then the exit code is 2
    And the error names the variable FLEET_MONITOR_FLEET

  @R-SETUP-001
  Scenario: An item that needs the user holds a step with a question and lettered options
    Given a fleet with a missing envoy
    When I run the setup check
    Then the envoy item holds a step with why, question, and lettered options
    And one option is marked recommended

  @R-SETUP-001
  Scenario: Every check runs after a failure
    Given a fleet whose configuration is wrong in two areas
    When I run the setup check
    Then both areas hold a wrong item

  @R-SETUP-001
  Scenario: Missing and wrong items come before the rest
    Given a fleet with one wrong item and several present items
    When I run the setup check with --all
    Then the wrong item is first in the items list

  @R-SETUP-002
  Scenario: Detected agents appear as info items and are never written to the map
    Given a herdr that lists an agent that is not in the agents map
    When I run the setup check
    Then an info item names the agent with its pane and workspace
    And the agents map is unchanged

  @R-SETUP-002
  Scenario: The error list holds one line per missing or wrong item
    Given a fleet with two wrong items
    When I run the setup check
    Then errors holds two lines in the form "[area] id: detail"
    And summary.text summarises the check report

  @R-SETUP-002
  Scenario: The agent-clis area finds each harness command on the path
    Given an agent whose harness command is not on the path
    When I run the setup check
    Then the agent-clis area holds a missing item for that command

  @R-SETUP-002
  Scenario: The names area finds a captain by role
    Given an agents map with an agent whose role is captain
    When I run the setup check
    Then the names area holds the captain as present

  @R-SETUP-002
  Scenario: A map with no captain and no admiral is missing a captain
    Given an agents map with no agent of role captain or admiral
    When I run the setup check
    Then the names area holds a missing item for the captain

  @R-SETUP-002
  Scenario: The agent-homes area finds a lane key that does not match its folder
    Given an agent whose lane key differs from its folder's lane
    When I run the setup check
    Then the agent-homes area holds a wrong item

  @R-SETUP-002
  Scenario: The inboxes area completes the inboxes of known agents and reports each path once
    Given a known agent whose home lacks the inbox folders
    When I run the setup check
    Then the inbox folders exist
    And each created path is reported once

  @R-SETUP-002
  Scenario: The task-board area reports a missing board
    Given a fleet with no board file
    When I run the setup check
    Then the task-board area holds a missing item

  @R-SETUP-002
  Scenario: The decision-log area reports a decision log that fails validation
    Given a decision log file that fails validation
    When I run the setup check
    Then the decision-log area holds a wrong item

  @R-SETUP-002
  Scenario: A work log with day files and no root file is wrong with a repair step
    Given a work log folder with day files and no root file
    When I run the setup check
    Then the work-log area holds a wrong item with a repair step

  @R-SETUP-002
  Scenario: A work log root with no day files is present
    Given a work log folder with a root file and no day files
    When I run the setup check
    Then the work-log area holds a present item

  @R-SETUP-002
  Scenario: A declined fleet monitor makes the daemon area present as declined
    Given a configuration with setup.fleet_monitor declined
    When I run the setup check
    Then the daemon area holds a present item that says declined

  @R-SETUP-002
  Scenario: The meta area appears only with a meta block or a submodule file
    Given a work root with no meta block and no submodule file
    When I run the setup check with --all
    Then the items hold no meta area item

  @R-SETUP-002
  Scenario: A declined envoy is remembered and gives no step
    Given a configuration with setup.envoy declined
    When I run the setup check
    Then the envoy area holds no step

  @R-SETUP-002
  Scenario: The push area is info when no urgent push is set and the offer is not remembered
    Given a policy with no urgent_push
    When I run the setup check twice
    Then the push area is info both times
    And the push item holds a step that offers the recommended setups

  @R-SETUP-002
  Scenario: A policy captain with no entry in a map that has entries is wrong
    Given a policy whose captain name is not in the agents map
    When I run the setup check
    Then the names area holds a wrong item naming the work area and the policy set command

  @R-SETUP-002
  Scenario: A policy captain with a seeded placeholder name says so
    Given a policy whose captain name is captain2 and a map that has no such entry
    When I run the setup check
    Then the wrong item says the name is a seeded placeholder

  @R-SETUP-002
  Scenario: A policy captain name matches the map ignoring case
    Given a policy whose captain name is Captain and a map entry captain
    When I run the setup check
    Then the policy captain item is present

  @R-SETUP-003
  Scenario: A role step lists the fleet roles and the work role templates
    Given a fleet with an agent that has no role
    When I run the setup check
    Then the role step lists the fleet roles and the shipped work role templates
    And it holds a name_question and a suggested_name

  @R-SETUP-003
  Scenario: Setup asks one question at a time with lettered options
    Given the setup flow instructions
    When I read them
    Then they say to ask the step questions one at a time
    And they say to give lettered options, a recommendation, and room for another answer

  @R-SETUP-003
  Scenario: Setup records each answer in the selected configuration
    Given the setup flow instructions
    When I read them
    Then they say to record each answer in the selected configuration

  @R-SETUP-003
  Scenario: Setup suggests captain and Envoy as the default names
    Given a fleet with no captain and no envoy
    When I run the setup check
    Then the captain step suggests the name captain
    And the envoy step suggests the name Envoy

  @R-SETUP-003
  Scenario: Setup stops and asks when an item stays after two reruns
    Given the setup flow instructions
    When I read them
    Then they say to stop and ask when an item stays after two reruns

  @R-SETUP-003
  Scenario: An at sign in an agent or fleet name becomes an underscore with references updated
    Given an agent name that holds an at sign and a reference to it in the configuration
    When I run the setup check
    Then the name and the reference both use an underscore
    And the notes report the old and the new name

  @R-SETUP-003
  Scenario: A name collision after the underscore change refuses the whole write
    Given two agent names that become the same name after the underscore change
    When I run the setup check
    Then nothing is written

  @R-SETUP-004
  Scenario: The check asks whether to install the relaunch command when it is not on the path
    Given a path with no agent-relaunch command
    When I run the setup check
    Then the agent-relaunch item holds a step that asks whether to install it into the user's local bin folder

  @R-SETUP-004
  Scenario: A declined answer is remembered as declined
    Given a configuration with setup.agent_relaunch declined
    When I run the setup check
    Then the agent-relaunch item is present as declined
    And it holds no step

  @R-SETUP-004
  Scenario: The command on the path needs no step
    Given a path that holds an agent-relaunch command
    When I run the setup check
    Then the agent-relaunch item is present and holds no step

  @R-SETUP-005
  Scenario: The check prints one YAML document with the fixed keys
    Given a fleet work root
    When I run the setup check
    Then the output is one YAML document
    And it holds fleet, work_root, items, fine, and notes

  @R-SETUP-005
  Scenario: Each item holds area, id, status, and detail
    Given a fleet with one missing item
    When I run the setup check
    Then the item holds area, id, a status of missing, and detail

  @R-SETUP-005
  Scenario: The status values are present, missing, wrong, and info
    Given a fleet with present, missing, wrong, and info items
    When I run the setup check with --all
    Then every item status is one of present, missing, wrong, or info

  @R-SETUP-006
  Scenario: A missing ignore file in the agents folder is created with the template entries
    Given a work root whose agents folder has no ignore file
    When I run the setup check
    Then the agents folder holds an ignore file with the entries *.lock, *.lock.break, _inbox/, and tmp/
    And the notes hold a created note

  @R-SETUP-006
  Scenario: A missing entry is added and existing lines stay
    Given an agents ignore file that holds a custom line and lacks the entry tmp/
    When I run the setup check
    Then the entry tmp/ is added
    And the custom line is unchanged

  @R-SETUP-006
  Scenario: A complete ignore file is unchanged
    Given an agents ignore file that holds every template entry
    When I run the setup check
    Then the ignore file is unchanged

  @R-SETUP-006
  Scenario: A dry run reports the ignore file as would_create
    Given a work root whose agents folder has no ignore file
    When I run the setup check with --dry-run
    Then the notes hold would_create for the ignore file
    And no file is written

  @R-SETUP-007
  Scenario: A harness whose goal plugin probe succeeds is present
    Given a harness definition whose goal requires a plugin and whose probe succeeds
    When I run the setup check
    Then the agent-clis area reports the plugin as present

  @R-SETUP-007
  Scenario: A harness whose goal plugin probe fails is missing with a step to install it
    Given a harness definition whose goal requires a plugin and whose probe fails
    When I run the setup check
    Then the agent-clis area holds a missing item with the plugin name
    And the item holds a step to install the plugin

  @R-SETUP-007
  Scenario: A harness with no probe is unverified and not failed
    Given a harness definition whose goal requires a plugin and has no probe
    When I run the setup check
    Then the agent-clis area reports the plugin as unverified
    And the item is not missing or wrong
    And the exit code is not raised by that item

  @R-SETUP-007
  Scenario: A harness with no goal requirement has no plugin item
    Given a harness definition with no goal requirement
    When I run the setup check
    Then the agent-clis area holds no plugin item for that harness

  @R-FLEET-003
  Scenario: A raw call file with an id and a final result is a documented exception
    Given a raw herdr call file that holds a fleet-send-exception id and a final result line delivered
    When I run kickoff
    Then the audit lists the call under documented_exceptions with its path and line, id, and reason
    And the audit does not list it as unexplained

  @R-FLEET-003
  Scenario: A raw call file with no final result stays unexplained
    Given a raw herdr call file that holds a fleet-send-exception id and no final result line
    When I run kickoff
    Then the audit lists the call as unexplained

  @R-FLEET-003
  Scenario: A raw herdr call with no exception file is unexplained
    Given a script that calls herdr directly and has no exception file
    When I run kickoff
    Then the audit lists the call as unexplained with its path and line

  @R-FLEET-009
  Scenario: A stale status mirror does not exist
    Given a fleet work root after a full kickoff
    When I look for a status file or roster file
    Then none exists

  @R-FLEET-012
  Scenario: The fleet rename counts agents in every listed and worker workspace
    Given a stopped fleet with a live agent in a worker workspace that a captain names only by label
    When I run fleet rename with a new name
    Then the rename is refused because a running agent was found
    And nothing is changed

  @R-FLEET-012
  Scenario: The fleet rename refuses when the workspace list cannot be read
    Given a fleet whose captain names a worker workspace by label and a herdr whose workspace list cannot be read
    When I run fleet rename with a new name
    Then the rename is refused and nothing is changed

  @R-FLEET-012
  Scenario: The fleet rename refuses when two captains claim one workspace
    Given a fleet whose two captains claim the same worker workspace
    When I run fleet rename with a new name
    Then the rename is refused and nothing is changed
