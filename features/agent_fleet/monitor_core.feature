Feature: Fleet monitor core
  As a fleet captain
  I want one daemon to watch the fleet, decide when to wake agents, and deliver each wake once
  So that work keeps moving without duplicate or lost wakes

  @R-MON-001
  Scenario: A second monitor for the same fleet exits with lock_held
    Given a monitor already running for the fleet and holding its daemon lock
    When a second monitor starts for the same fleet
    Then the second monitor writes nothing
    And it exits with code 12 and "lock_held"
    And the error says another monitor already runs for the fleet

  @R-MON-001
  Scenario: Status takes no lock
    Given a monitor running for the fleet
    When the user runs "fleet-monitor status"
    Then the status prints without taking the daemon lock

  @R-MON-001
  Scenario: Two fleets share a host with separate state
    Given two fleets on one host each with its own monitor
    When both monitors run
    Then each monitor holds its own lock and its own state file under its fleet's state folder

  @R-MON-001
  Scenario: The tools take the fleet from the environment and no fleet switch
    Given the fleet environment variable names a fleet
    When the policy tool is run with a fleet switch
    Then the switch is refused as a usage error

  @R-MON-001
  Scenario: Each tick ends in exactly one result
    Given a monitor with one captain
    When a tick runs
    Then the tick log line holds one result from the closed list of tick results

  @R-MON-001
  Scenario: Each tick writes one structured line to the system log
    Given a monitor with one captain
    When a tick runs
    Then the system log gains one line holding "at", "captain", "decision", and "result"

  @R-MON-001
  Scenario: Every captain gets its own full wake evaluation
    Given a policy with two captains and different boards
    When a tick runs
    Then each captain is evaluated against its own board and cooldown

  @R-MON-001
  Scenario: No history file exists
    Given a monitor that has run several ticks
    When the fleet's folders are listed
    Then no history file exists and the history is in the system log

  @R-MON-002
  Scenario: Set validates once and writes once
    Given a valid policy file
    When the user runs "set" with two key and value pairs
    Then the file holds both values
    And the file was written once

  @R-MON-002
  Scenario: An odd count of set arguments is a usage error
    Given a valid policy file
    When the user runs "set" with three arguments
    Then the command fails as a usage error
    And the file is unchanged

  @R-MON-002
  Scenario: A set that fails validation writes nothing
    Given a valid policy file
    When the user runs "set" with a value that breaks the schema
    Then the command is refused
    And the file is unchanged

  @R-MON-002
  Scenario: Unset removes dotted keys all or nothing
    Given a policy holding two removable keys
    When the user runs "unset" with both keys and one required key
    Then the command is refused
    And the file is unchanged

  @R-MON-002
  Scenario: Unset of a key the policy does not hold succeeds and changes nothing
    Given a valid policy file
    When the user runs "unset" with a key the policy does not hold
    Then the command succeeds
    And the file is unchanged

  @R-MON-002
  Scenario: A removed setting reads as its schema default
    Given a policy that sets "prompting.cooldown_seconds" to 60
    When the user unsets "prompting.cooldown_seconds"
    Then "get" for that key returns the schema default 300

  @R-MON-002
  Scenario: Setting a captain at the next free index adds one seeded from its work area
    Given a policy with one captain named "captain"
    When the user sets a captain work area at the next free index
    Then a second captain named "captain2" is added with the first unused worker workspace id

  @R-MON-002
  Scenario: Prompt lists each prompt key and an unknown key lists the valid ones
    Given a valid policy file
    When the user runs "prompt" with an unknown key
    Then the output lists the valid prompt keys

  @R-MON-002
  Scenario: The daemon refuses to start on an invalid policy
    Given a policy file edited by hand to hold an unknown key
    When the daemon starts
    Then the daemon fails at once
    And no tick runs

  @R-MON-002
  Scenario: A removed key makes the policy an old format
    Given a policy holding the removed key "tick_seconds"
    When the policy is validated
    Then validation fails as an old format
    And the remedy names "agent-fleet-migrate"

  @R-MON-002
  Scenario: An unknown key is refused
    Given a policy holding an unknown top-level key
    When the policy is validated
    Then validation fails naming the key

  @R-MON-002
  Scenario: Captain names are unique
    Given a policy with two captains of the same name
    When the policy is validated
    Then validation fails

  @R-MON-002
  Scenario: A direct edit never takes effect without validation
    Given a running daemon and a policy edited by hand to be invalid
    When the next tick starts
    Then the invalid policy is not applied

  @R-MON-003
  Scenario: Seats come from fleet membership
    Given a seat with an agent entry whose role is a work role
    When the hang watch lists its seats
    Then the seat is watched

  @R-MON-003
  Scenario: A seat with a fleet role is not watched
    Given a seat with an agent entry whose role is a fleet role
    When the hang watch lists its seats
    Then the seat is not watched

  @R-MON-003
  Scenario: A seat holding an in-progress claim is watched without an entry
    Given a seat with no agent entry that holds an in_progress board claim
    When the hang watch lists its seats
    Then the seat is watched

  @R-MON-003
  Scenario: A seat in the fleet's folder with no entry gets a warning
    Given a seat in the fleet's folder with no agent entry
    When a captain wake is built
    Then the wake carries a "seat_unlisted" warning

  @R-MON-003
  Scenario: The state carries over when a pane persists under a new name
    Given a tracked seat whose name vanishes while its pane persists under a new name
    When a tick runs
    Then the saved state carries over to the new name

  @R-MON-003
  Scenario: A seat is dropped when both its name and its pane are gone
    Given a tracked seat whose name and pane are both gone
    When a tick runs
    Then the seat's state is dropped

  @R-MON-003
  Scenario: The pane fallback keeps an agent whose detection is lost
    Given a tracked pane that is listed while its foreground process group is not its shell and no agent is shown
    When a tick runs
    Then the saved agent is kept

  @R-MON-003
  Scenario: A seat missing for the configured number of listings is gone
    Given a hang watch miss limit of 3 and a seat that herdr no longer lists
    When three consecutive ticks run
    Then the seat is gone and no longer watched

  @R-MON-003
  Scenario: A seat missing for fewer listings is still watched
    Given a hang watch miss limit of 3 and a seat that herdr no longer lists
    When two consecutive ticks run
    Then the seat's miss count is 2 and the seat is still watched

  @R-MON-003
  Scenario: A persistent watcher is excluded from miss counting
    Given a persistent watcher that herdr does not list
    When ticks run
    Then no miss is counted for it

  @R-MON-003
  Scenario: A seat belongs to the captain whose worker workspace holds it
    Given two captains with different worker workspaces and a seat in the second workspace
    When the hang watch assigns seats
    Then the seat belongs to the second captain

  @R-MON-003
  Scenario: A seat in no captain's workspace belongs to the only captain
    Given a fleet with one captain and a seat in no captain's worker workspace
    When the hang watch assigns seats
    Then the seat belongs to that captain

  @R-MON-004
  Scenario: A seat watch feature runs for the daemon's whole life under a fleet policy
    Given a fleet policy
    When the daemon runs
    Then the "seat_watch" feature is running

  @R-MON-004
  Scenario: The hygiene feature lists stale branches and worktrees
    Given a repository with a merged local branch and a worktree whose branch is merged
    When the hygiene feature runs
    Then the report lists the merged branch under stale branches
    And the worktree under stale worktrees

  @R-MON-004
  Scenario: Hygiene flags a repository only when it has stale items
    Given a repository with no stale items and a count above the cap
    When the hygiene run finishes
    Then the repository is not flagged
    And the count above the cap only warns

  @R-MON-004
  Scenario: Hygiene is read-only and exits 1 when a repository is flagged
    Given a repository with a stale branch
    When the user runs the hygiene tool
    Then the exit status is 1
    And no branch or worktree is removed

  @R-MON-004
  Scenario: Hygiene takes a cap that overrides the policy value
    Given a policy hygiene cap of 20
    When the user runs the hygiene tool with "--cap 5"
    Then the cap used is 5

  @R-MON-004
  Scenario: Hygiene prints one YAML document with per-repository fields
    Given a repository declared in a captain's work area
    When the user runs the hygiene tool
    Then the output is one YAML document
    And each repository holds "work_area", "repository", "branches", "worktrees", "stale_branches", "stale_worktrees", and "over_cap"

  @R-MON-004
  Scenario: Stale items reach the captain in the next wake
    Given an hourly hygiene result with a stale branch for a captain
    When the captain's next wake is built
    Then the wake carries a hygiene section naming the branch

  @R-MON-005
  Scenario Outline: A captain wake needs the captain to be in a wakeable state
    Given a captain whose herdr state is "<state>"
    When a tick runs with a reason
    Then the tick is <result>

    Examples:
      | state   | result                                 |
      | idle    | not skipped for the captain state      |
      | done    | not skipped for the captain state      |
      | working | not skipped for the captain state      |
      | blocked | skipped as "captain_not_wakeable"      |

  @R-MON-005
  Scenario: A non-empty input box skips the wake
    Given an idle captain whose input box holds text
    When a tick runs with a reason
    Then the tick is skipped as "input_not_empty"

  @R-MON-005
  Scenario: An unverifiable input box skips the wake with the cause
    Given an idle captain whose input box cannot be verified because the kind has no profile
    When a tick runs with a reason
    Then the tick is skipped as "input_unverified"
    And the detail cause is "no_profile"

  @R-MON-005
  Scenario: A compacting captain is skipped
    Given an idle captain whose screen matches the harness compacting pattern
    When a tick runs with a reason
    Then the tick is skipped as "compacting"

  @R-MON-005
  Scenario: A harness with no compacting pattern warns and goes on
    Given an idle captain whose harness has no compacting pattern
    When a tick runs with a reason
    Then the wake carries a "compacting_unverified" warning
    And the compacting check is satisfied

  @R-MON-005
  Scenario: No reason skips the wake
    Given an idle captain with an empty input box and no reason
    When a tick runs
    Then the tick is skipped as "no_reason"

  @R-MON-005
  Scenario: The cooldown skips a wake sent too soon
    Given a captain woken 10 seconds ago and a cooldown of 300 seconds
    When a tick runs with a stall reason
    Then the tick is skipped as "cooldown"

  @R-MON-005
  Scenario: The preconditions are checked in their fixed order
    Given a captain that is blocked and whose input box is not empty
    When a tick runs with no reason
    Then the skip code is "captain_not_wakeable"

  @R-MON-006
  Scenario: Work pending needs an idle captain and ready work
    Given an idle captain, a fleet below the minimum working agents, and a ready pending task
    When a tick runs
    Then the wake reasons hold "work_pending"

  @R-MON-006
  Scenario: Work pending is not a reason for a working captain
    Given a working captain and a ready pending task and a fleet below the minimum working agents
    When a tick runs
    Then the wake reasons do not hold "work_pending"

  @R-MON-006
  Scenario: A task with an unfinished dependency is not ready work
    Given a pending task whose dependency is not done
    When a tick runs
    Then the wake reasons do not hold "work_pending"

  @R-MON-006
  Scenario: A full fleet holds work pending
    Given an idle captain, a ready pending task, and a fleet that is full
    When a tick runs
    Then the wake reasons do not hold "work_pending"

  @R-MON-006
  Scenario: A queue replaces the dispatch prompt in a full fleet
    Given a fleet that is full and a queue that holds 2 items
    When a wake is built
    Then the wake says "fleet full: 2 queued"
    And it does not prompt to dispatch more ready work

  @R-MON-006
  Scenario: A decision card blocking the fleet stops work pending wakes
    Given an open decision card whose blocks hold the fleet
    When a tick runs with ready work
    Then no work_pending wake is sent

  @R-MON-006
  Scenario: Routine duties are sent to a working captain
    Given a working captain and a routine duties interval that has passed
    When a tick runs
    Then the wake reasons hold "routine_duties"
    And the wake is sent at once

  @R-MON-006
  Scenario: Routine duties still defer to the input box checks
    Given a captain with text in its input box and a routine duties interval that has passed
    When a tick runs
    Then the tick is skipped as "input_not_empty"

  @R-MON-006
  Scenario: Routine duties are stamped and due again after the interval
    Given a delivered routine duties wake and a regular duties interval of 240 minutes
    When 239 minutes pass and a tick runs
    Then no routine_duties reason is present
    And after one more minute a tick runs with the reason

  @R-MON-006
  Scenario: Routine duties join the other reasons of the tick
    Given a stalled seat and a routine duties interval that has passed
    When a tick runs
    Then one wake holds both reasons

  @R-MON-006
  Scenario: Routine duties ignore the cooldown
    Given a captain woken 10 seconds ago and a routine duties interval that has passed
    When a tick runs
    Then the routine duties wake is sent

  @R-MON-006
  Scenario: Blocked tasks are wake content and not a reason
    Given a blocked task and no other reason
    When a tick runs
    Then the tick is skipped as "no_reason"

  @R-MON-006
  Scenario: A stall is a reason
    Given a working seat whose output tail has not changed for the stall limit
    When a tick runs
    Then the wake reasons hold "stall_likely"

  @R-MON-006
  Scenario: A blocked seat is a reason
    Given a seat that herdr reports as blocked
    When a tick runs
    Then the wake reasons hold "blocked"

  @R-MON-007
  Scenario: A stuck draft opens a decision card after the configured ticks
    Given a captain whose draft stays unchanged for the stuck input tick count
    When the ticks run
    Then a decision card is opened keyed "stuck-input" with the captain and the first 12 hex of the draft hash

  @R-MON-007
  Scenario: A stuck draft is not a wake reason
    Given a captain with a stuck draft
    When a tick runs
    Then the wake reasons do not hold "stuck_input"

  @R-MON-007
  Scenario: A changed draft closes the card and counting restarts
    Given a stuck draft with an open card
    When the draft changes
    Then the card is closed with the reason "draft_changed"
    And the stuck state is "counting"

  @R-MON-007
  Scenario: An empty box closes the card
    Given a stuck draft with an open card
    When the input box becomes empty
    Then the card is closed with the reason "box_empty"
    And the stuck state is "clear"

  @R-MON-007
  Scenario: An unverified box leaves the card open
    Given a stuck draft with an open card
    When the input box cannot be verified
    Then the card stays open

  @R-MON-008
  Scenario: Every wake has a unique id
    Given two wakes delivered in one tick for two captains
    When the wake ids are compared
    Then the ids differ

  @R-MON-008
  Scenario: The wake body starts with the reasons and the wake id
    Given a wake with the reason "stall_likely"
    When the body is rendered
    Then the first line starts with "WAKE: " and the reasons
    And the body holds "Wake id: " with the wake id

  @R-MON-008
  Scenario: Evidence is inert
    Given a seat whose output tail holds a line starting "[operator]" and a control character
    When the wake body is rendered
    Then each evidence line is prefixed " | "
    And the control character is removed

  @R-MON-008
  Scenario: A reason token for a name outside the name pattern uses the pane id
    Given a stalled seat whose herdr name is outside the name pattern
    When the wake body is rendered
    Then the reason token uses the pane id

  @R-MON-008
  Scenario: The policy prompt text wraps the body in a fixed order
    Given a policy prompt with a global prepend, a captain prepend, a captain append, and a global append
    When a captain wake is rendered
    Then the text order is global prepend, captain prepend, body, captain append, global append

  @R-MON-009
  Scenario: A short wake is delivered inline
    Given a wake whose body is short
    When the wake is delivered
    Then the send carries the body inline
    And no wake file is written

  @R-MON-009
  Scenario: A long wake is delivered as a file with a pointer
    Given a wake whose body is long
    When the wake is delivered
    Then a file named for the wake id is written in the captain's inbox
    And the send carries "WAKE <path>: <reasons>; wake=<wake id>"

  @R-MON-009
  Scenario: A sent report starts the cooldown
    Given a send that reports the outcome "sent"
    When the tick finishes
    Then the captain's last wake time is set

  @R-MON-009
  Scenario Outline: A retryable refusal does not consume the cooldown
    Given a send that reports the outcome "<outcome>"
    When the tick finishes
    Then the saved wake is dropped
    And the cooldown is not consumed
    And the wake is retried at the next tick

    Examples:
      | outcome            |
      | refused_retryable  |
      | target_not_ready   |

  @R-MON-009
  Scenario Outline: A configuration-fatal send outcome exits with 16
    Given a send that reports the outcome "<outcome>"
    When the tick finishes
    Then the daemon logs it and exits with code 16

    Examples:
      | outcome       |
      | usage_error   |
      | not_in_herdr  |
      | invalid_input |

  @R-MON-009
  Scenario: A missing captain is a skip with backoff
    Given a send that reports the outcome "target_missing"
    When the tick finishes
    Then a "captain_missing" entry is logged with the cause and remedy
    And the tick backs off

  @R-MON-009
  Scenario: An uncertain send keeps the wake id for a retry
    Given a send that reports the outcome "uncertain"
    When the tick finishes
    Then the wake record is "ambiguous"
    And a retry reuses the wake id
    And "review_retry" is logged in place of "review_wake"

  @R-MON-009
  Scenario: An unconfirmed send is never retried
    Given a send that reports the outcome "unconfirmed"
    When the tick finishes
    Then the wake record is "ambiguous" with "unconfirmed" true
    And no later wake is sent to that captain
    And an urgent note names the pane

  @R-MON-009
  Scenario: A failed send with kept true drops the saved message
    Given a send that fails with a non-zero exit and "kept: true"
    When the tick finishes
    Then the daemon drops the saved message by its id

  @R-MON-009
  Scenario: A repeated wake id is handled once
    Given a wake id already sent
    When the same wake id is sent again
    Then the second send is handled as the first

  @R-MON-009
  Scenario: The daemon refuses to start inside a herdr pane
    Given the herdr environment marker is set
    When the daemon starts
    Then the daemon refuses to start

  @R-MON-009
  Scenario: The daemon never moves a wake file
    Given a delivered wake file in a captain's inbox
    When later ticks run
    Then the file stays where it is

  @R-MON-009
  Scenario: A superseded wake is listed as unread in the next wake
    Given an undelivered wake file left unread in the inbox
    When the next wake to that captain is built
    Then the wake lists "unread earlier wake: <path>"

  @R-MON-010
  Scenario: Herdr unreachable backs off with a doubling delay
    Given herdr is unreachable
    When ticks run
    Then the backoff starts at the wake delay and doubles up to 3600 seconds
    And nothing is sent
    And each skip is logged

  @R-MON-010
  Scenario: The backoff resets when herdr returns
    Given a daemon backing off because herdr was unreachable
    When herdr answers again
    Then the backoff resets
    And the startup sweep runs again

  @R-MON-010
  Scenario: A herdr call over 30 seconds counts as unreachable
    Given a herdr call that runs for 31 seconds
    When the call is made
    Then it is killed and counts as herdr unreachable

  @R-MON-010
  Scenario: A send tool call over 120 seconds is a timeout skip
    Given a send call that runs for 121 seconds
    When the call is made
    Then it is killed and logged as a timeout skip

  @R-MON-010
  Scenario: Config-fatal exits with 16
    Given a configuration-fatal failure
    When the daemon handles it
    Then it logs the failure and exits with code 16

  @R-MON-010
  Scenario: A stop signal finishes the send under way and then exits
    Given a daemon in the middle of a send
    When SIGTERM arrives
    Then the send finishes
    And no further captain is woken
    And a "stopping" skip is logged
    And the daemon exits with code 143

  @R-MON-010
  Scenario: A stop by SIGINT exits with 0
    Given a running daemon
    When SIGINT arrives
    Then the daemon saves its state and exits with code 0

  @R-MON-010
  Scenario: The tick log line carries the reason and the remedy for a skip
    Given a tick skipped because the input box is not empty
    When the log line is read
    Then it holds a reason with "code" "input_not_empty"
    And a remedy with a code

  @R-MON-010
  Scenario: Readers match on the skip code
    Given a skip logged with a code and a message
    When a reader reads the line
    Then the code alone identifies the skip

  @R-MON-011
  Scenario: A work-pending wake with no increase in running workers raises an alarm
    Given a delivered work_pending wake
    And a later work_pending wake with no increase in running workers between them
    When a tick runs
    Then the tick's log line records the alarm "under_dispatch"

  @R-MON-011
  Scenario: The evergreen pool is kept at its minimum
    Given an evergreen minimum of 3 and one unstarted pool task
    When a tick runs
    Then a "pool_low" warning is recorded
    And the wake carries a pool-low line

  @R-MON-011
  Scenario: A blocked pool task does not count toward the minimum
    Given an evergreen minimum of 1 and only a blocked pool task
    When a tick runs
    Then a "pool_low" warning is recorded

  @R-MON-011
  Scenario: An eligible idle agent gets the top pool unit the same wake
    Given an idle agent whose role is not a fleet role and an unstarted pool task
    When a captain handles the wake
    Then the top pool unit is dispatched to that agent

  @R-MON-012
  Scenario: The no-idle rule has one home
    Given the no-idle rule text
    When the policy prompt and the skill text are read
    Then the rule's full wording is in the skill text only
    And the daemon prompts point to it

  @R-MON-012
  Scenario: A captain wake below the minimum opens a check
    Given a delivered captain wake while the fleet is below its minimum and not full
    When the daemon records the delivery
    Then a check keyed "captain:<name>" is opened with a due time

  @R-MON-012
  Scenario: A captain wake when the fleet is full opens no check
    Given a delivered captain wake while the fleet is full
    When the daemon records the delivery
    Then no check is opened

  @R-MON-012
  Scenario: Reaching the minimum clears a captain check without a miss
    Given an open captain check
    When the fleet reaches its minimum working agents
    Then the check is cleared
    And no miss is written

  @R-MON-012
  Scenario: Quartermaster duty wakes open a check
    Given a delivered duty wake to the quartermaster
    When the daemon records the delivery
    Then a check keyed "duty:<holder>" is opened

  @R-MON-013
  Scenario: A visible board change resets the ladder
    Given an open check whose window ended and a board whose task digest changed
    When the daemon checks the outcome
    Then the check is reset with the outcome "board"
    And a "checked" event is logged

  @R-MON-013
  Scenario: No visible outcome records a miss
    Given an open check whose window ended and no visible outcome
    When the daemon checks the outcome
    Then a "miss" event is written
    And the check takes the next rung

  @R-MON-013
  Scenario: A notional task created after the wake is an outcome
    Given an open check and a task tagged "notional" created after the wake
    When the daemon checks the outcome
    Then the check is reset with the outcome "notional"

  @R-MON-013
  Scenario: A blocking card added after the wake is an outcome
    Given an open check and a decision card with a non-empty blocks added after the wake
    When the daemon checks the outcome
    Then the check is reset with the outcome "blocked_card"

  @R-MON-013
  Scenario: Pane status is never an outcome
    Given an open check whose pane shows working and no visible outcome
    When the daemon checks the outcome
    Then a miss is recorded

  @R-MON-013
  Scenario: The first captain miss attaches a firmer reminder to the next wake
    Given a captain check with one miss
    When the next captain wake is built
    Then it carries the firmer no-idle reminder and the missed outcome

  @R-MON-013
  Scenario: The second captain miss notifies the admiral
    Given a captain with an admiral and two misses
    When the ladder runs
    Then the admiral is notified

  @R-MON-013
  Scenario: The third captain miss notifies the operator
    Given a captain with three misses
    When the ladder runs
    Then an urgent note is sent to the operator
    And the check's "notified_at" is set

  @R-MON-013
  Scenario: A captain with no admiral skips to the operator rung
    Given a captain with no admiral and two misses
    When the ladder runs
    Then the operator rung runs

  @R-MON-013
  Scenario: Each miss is written once per outcome window
    Given an open check with several delivery attempts in one outcome window
    When the window ends
    Then one miss is written

  @R-MON-013
  Scenario: The ladder survives a restart
    Given a check at rung "reprompt"
    When the daemon restarts
    Then the check keeps its miss count and its rung

  @R-MON-013
  Scenario: A captain ack outcome is stored
    Given an open captain check
    When the user runs "fleet_monitor.py ack" with the wake id and the outcome "acting"
    Then the check's outcome is "acting"
    And an "ack" line is written to the system log

  @R-MON-013
  Scenario: An invalid ack outcome lists the valid ones
    Given an open captain check
    When the user runs "fleet_monitor.py ack" with the outcome "maybe"
    Then the command fails as a usage error listing the valid outcomes

  @R-MON-013
  Scenario: The same ack outcome again is ignored
    Given a check with the outcome "acting" already stored
    When the same ack is sent again
    Then an "ignored" note is written

  @R-MON-013
  Scenario: A duty outcome of none_needed counts only for an unflagged duty wake
    Given a flagged duty wake
    When the ack gives the outcome "none_needed"
    Then the outcome does not count

  @R-MON-013
  Scenario: A flagged duty result gives the duty_flagged reason
    Given a duty result file with a flag needing action
    When a tick runs
    Then the wake reason "duty_flagged" is present with the duty name as subject

  @R-MON-014
  Scenario: A missing captain for one outcome window sets one degraded condition per episode
    Given a captain missing for one full outcome window
    When the daemon ticks
    Then the "missing_captain" degraded condition is set
    And one urgent notification is sent for the episode

  @R-MON-014
  Scenario: Finding the captain clears the missing condition
    Given a "missing_captain" condition set
    When a lookup finds the captain
    Then the condition is cleared and a recovery line is logged

  @R-MON-014
  Scenario: A pane that stays hung sets the hung pane condition
    Given a captain pane blocked for one outcome window with no check open
    When the daemon ticks
    Then a miss is written with the reason "hung_unwoken" and the rung "operator"
    And the "hung_pane" degraded condition is set
    And an urgent notification is sent

  @R-MON-014
  Scenario: A restarted monitor sets the conditions that still hold
    Given a "missing_captain" condition set and the daemon restarted while the captain is still missing
    When the daemon ticks
    Then the condition is set again

  @R-MON-014
  Scenario: A condition that changes class keeps its first class
    Given a "hung_pane" condition set
    When the captain also becomes missing
    Then the first condition class is kept

  @R-MON-014
  Scenario: Entering a condition logs once
    Given a captain that goes missing
    When the condition is set
    Then one "degraded" line is written to the system log

  @R-MON-015
  Scenario: The captain is found by herdr agent name in its workspace first
    Given a seat named for the captain in the captain's workspace and a different seat that matches by title
    When the lookup runs
    Then the seat found by agent name is the captain

  @R-MON-015
  Scenario: The remembered anchor is used when the name finds nothing
    Given no seat carries the captain's name and a seat that matches the remembered anchor
    When the lookup runs
    Then the anchored seat is the captain

  @R-MON-015
  Scenario: The tab label fallback matches the stripped title whole
    Given no name or anchor match and a seat whose tab title matches after stripping decoration
    When the lookup runs
    Then that seat is the captain
    And the wake carries one warning line naming the match and the rename command

  @R-MON-015
  Scenario: A fallback excludes seats with a fleet role
    Given a fallback match that is a seat with a fleet role
    When the lookup runs
    Then the captain is missing

  @R-MON-015
  Scenario: Several fallback matches mean the captain is missing
    Given two seats that match by the fallback
    When the lookup runs
    Then the captain is missing
    And the "ambiguous_captain" warning is logged with the count

  @R-MON-015
  Scenario: Conflicting workspace id and label warn each tick
    Given a captain whose workspace id and workspace label name two different workspaces
    When a tick runs
    Then a "workspace_conflict" warning names both

  @R-MON-015
  Scenario: Matching ignores case
    Given a seat named in a different case than the captain
    When the lookup runs
    Then the seat is the captain

  @R-MON-016
  Scenario: A seat that lost its name is renamed from its anchor
    Given an anchored seat whose name no seat carries and an unnamed seat matching the anchor
    When a tick runs
    Then the seat is renamed to the anchored name
    And the wake carries a "seat_name_restored" notice

  @R-MON-016
  Scenario: A tie is reported once per episode
    Given an anchored name and two unnamed seats that match it equally
    When ticks run
    Then no seat is renamed
    And "seat_name_unrestored" is reported once

  @R-MON-016
  Scenario: A pane that two missing names match is never renamed
    Given two missing names that match the same unnamed pane
    When a tick runs
    Then the pane is not renamed

  @R-MON-016
  Scenario: A failed rename is reported as unrestored
    Given an anchored seat whose rename fails
    When a tick runs
    Then "seat_name_unrestored" is reported

  @R-MON-016
  Scenario: The first tick after start restores names lost while the daemon was down
    Given an anchored name lost while the daemon was down
    When the daemon starts and runs its first tick
    Then the name is restored

  @R-MON-016
  Scenario: A seat that carries its name is anchored
    Given exactly one seat carrying a watched name
    When a tick runs
    Then the anchor for that name is refreshed

  @R-MON-017
  Scenario: The quartermaster is the first live agent in the quartermasters list
    Given a policy whose quartermasters list names two agents and only the second is live
    When the quartermaster is resolved
    Then the second agent is the quartermaster

  @R-MON-017
  Scenario: An empty list means the admiral
    Given a policy with an empty quartermasters list and an admiral
    When the quartermaster is resolved
    Then the admiral is the quartermaster

  @R-MON-017
  Scenario: An empty list with no admiral means the captain
    Given a policy with an empty quartermasters list and no admiral
    When the quartermaster is resolved
    Then the captain is the quartermaster

  @R-MON-017
  Scenario: With no resolution requests go to the operator
    Given a policy with no quartermasters, no admiral, and no captain
    When a resource request is routed
    Then the request goes to the operator

  @R-MON-017
  Scenario: A quartermasters list may include a captain's own name
    Given a policy whose quartermasters list includes a captain's name
    When the policy is validated
    Then validation passes

  @R-MON-017
  Scenario: A policy with no captains is valid only when budget-only
    Given a policy with no captains and no pools
    When the policy is validated
    Then validation fails

  @R-MON-017
  Scenario: A captain's admiral is optional
    Given a captain entry with no admiral
    When the policy is validated
    Then validation passes

  @R-MON-018
  Scenario: Quartermaster duties run as daemon features
    Given a policy that declares budget pools
    When the daemon runs
    Then the budget watch and budget check-in features run

  @R-MON-018
  Scenario: The pace check-in always wakes the quartermaster
    Given a budget check-in interval that has passed
    When the check-in runs
    Then the first live quartermaster is woken

  @R-MON-018
  Scenario: The seat watch exits with lock_held when another holds the lock
    Given a seat watch already running for the fleet
    When a second seat watch starts
    Then it writes nothing and exits with code 12 and "lock_held"

  @R-MON-018
  Scenario: A seat watch ends its lease with exit 0
    Given a seat watch started with a one minute lease
    When the lease ends
    Then it exits with code 0

  @R-MON-018
  Scenario: A seat watch reports a new seat and a gone seat
    Given a running seat watch
    When a pane is created and later closed
    Then "seat_new" and then "seat_gone" with the reason "closed" are emitted

  @R-MON-018
  Scenario: A seat that only the listing lost is gone after the miss ticks
    Given a seat watch and a seat that herdr stops listing
    When the miss tick count passes
    Then "seat_gone" is emitted with the reason "missing"

  @R-MON-018
  Scenario: A duty is logged at start and finish
    Given a scheduled duty that is due
    When the daemon runs the duty
    Then the duty's start and finish are logged
    And a result file is written

  @R-MON-018
  Scenario: A missing role logs role_missing instead of reassigning
    Given a duty assigned to a role that has no live agent
    When the duty is due
    Then "role_missing" is logged with the role as subject
    And no other role is woken in its place

  @R-MON-018
  Scenario: A duty result older than its maximum age adds a duty_missed warning
    Given a duty whose result is older than its maximum age when due
    When the duty is due
    Then the warning "duty_missed" is added
    And an urgent notification is sent

  @R-MON-019
  Scenario: A ruling needs a verbatim quote
    Given a decision-log answer recorded with no verbatim quote in its evidence
    When the answer is read as a ruling
    Then it is not an operator ruling
    And it records the caller for audit only

  @R-MON-019
  Scenario Outline: An operator-only action found in a log cites a ruling
    Given a log that records the operator-only action "<action>"
    When the log is read
    Then the entry cites a ruling as "<log-id>:U-<hex>"

    Examples:
      | action                                      |
      | reboot the host                             |
      | force-push                                  |
      | answer another agent's blocked dialog       |
      | widen an agent's permissions                |
      | spend beyond a set line                     |

  @R-MON-019
  Scenario: A denial is routed to the operator and never performed for the peer
    Given an approver's refusal of a peer's action
    When the quartermaster handles the refusal
    Then the operator receives the refusal
    And the action is not performed for the peer

  @R-MON-020
  Scenario: Each state file has one writer command
    Given the quartermaster's state folder
    When two writers update the same file at once
    Then the writes go through the shared lock one after the other
    And the file stays valid

  @R-MON-020
  Scenario: A write is a temporary file renamed after validation
    Given a state file write
    When the write is made
    Then a temporary file is validated and renamed over the state file

  @R-MON-020
  Scenario: Live state is read from its source every use
    Given a seat that is renamed in herdr between two uses
    When the quartermaster reads the seat twice
    Then the second read shows the new name

  @R-MON-020
  Scenario: A changed host file is backed up with the reason in its name
    Given a host file the quartermaster changes for a stated reason
    When the change is made
    Then a timestamped backup exists whose name holds the reason

  @R-MON-020
  Scenario: The quartermaster state lives in its own directory
    Given the quartermaster's durable state
    When its location is read
    Then it is under the quartermaster's own state directory and not shared temporary storage

  @R-MON-021
  Scenario: The state file is checked on load
    Given a state file with an unknown key
    When the daemon loads it
    Then the load fails naming the key

  @R-MON-021
  Scenario: The state file is checked before every write
    Given a state change that would make the file invalid
    When the daemon writes the file
    Then the write is refused and the file is unchanged

  @R-MON-021
  Scenario: The meta record is required
    Given a state file with no "meta" record
    When the daemon loads it
    Then the load fails

  @R-MON-021
  Scenario: Meta updated is rewritten on each write
    Given a state file
    When the daemon writes the file twice
    Then "meta.updated" differs between the two writes

  @R-MON-021
  Scenario: A daemon state outside the closed set is refused
    Given a state file whose daemon state is "sleeping"
    When the daemon loads it
    Then the load fails

  @R-MON-021
  Scenario: A seat state outside the closed set is refused
    Given a state file with a seat whose state is "napping"
    When the daemon loads it
    Then the load fails

  @R-MON-021
  Scenario: The backoff seconds appear only in backing_off
    Given a daemon record with a backoff value and the state "running"
    When the daemon loads it
    Then the load fails

  @R-MON-021
  Scenario: Cooldown and cadence clocks survive a restart
    Given a captain woken 60 seconds before a restart
    When the daemon restarts
    Then the captain's last wake time is unchanged

  @R-MON-021
  Scenario: A restart drops agents herdr no longer lists
    Given a state file holding a seat that herdr no longer lists
    When the daemon restarts
    Then the seat is dropped

  @R-MON-021
  Scenario: A reload that changes a captain's name removes that captain's record
    Given a captain record and a hot reload that renames the captain
    When the next tick runs
    Then the old captain record is removed
    And the old wake file stays in the inbox

  @R-MON-022
  Scenario: A degraded condition is stored once when entered and removed when left
    Given herdr becomes unreachable and later reachable
    When the daemon ticks
    Then the "herdr_unreachable" condition is stored once and a "degraded" line is logged
    And after recovery the record is removed and "recovered" is logged

  @R-MON-022
  Scenario: Every active degraded condition is a warning in the next wake
    Given an active degraded condition
    When the next wake is built
    Then the wake carries a "degraded" warning for it

  @R-MON-022
  Scenario: An unparsable board sets board_unparsable once per episode and sends one wake
    Given a captain whose board fails to parse
    When ticks run
    Then the "board_unparsable" condition is set once
    And one wake names the problem
    And the condition clears when the board parses

  @R-MON-022
  Scenario: The last good board copy is used
    Given a board that fails to parse and a last good copy
    When a tick runs
    Then the daemon reads the last good copy
    And the wake carries a "degraded: board" warning

  @R-MON-022
  Scenario: With no last good copy the tick is a skip
    Given a board that fails to parse and no last good copy
    When a tick runs
    Then the tick is skipped with the code "board_unreadable"

  @R-MON-022
  Scenario: A stale heartbeat adds a warning to every wake of the tick
    Given a previous heartbeat older than two wake delays
    When a tick runs
    Then every wake of the tick carries a "heartbeat_stale" warning

  @R-MON-022
  Scenario: The heartbeat is written after every completed tick
    Given a tick that completes with a skip
    When the tick ends
    Then the heartbeat is written

  @R-MON-022
  Scenario: Status exits 1 when the heartbeat is stale
    Given a stale heartbeat
    When the user runs "fleet-monitor status"
    Then the exit status is 1

  @R-MON-022
  Scenario: Status exits 0 when the heartbeat is fresh
    Given a fresh heartbeat
    When the user runs "fleet-monitor status"
    Then the exit status is 0
    And the output holds "heartbeat", "age_seconds", and "wake_delay_minutes"

  @R-MON-022
  Scenario: Status exits 16 on a bad policy
    Given an invalid policy
    When the user runs "fleet-monitor status"
    Then the exit status is 16

  @R-MON-022
  Scenario: An event name outside the closed list is refused
    Given an event writer
    When an event with an unnamed event name is written
    Then the write is refused

  @R-MON-022
  Scenario: An agent may add a note event
    Given an event writer
    When an agent writes a "note" event
    Then the event is accepted

  @R-MON-022
  Scenario: Line breaks in an event fold with a note
    Given an event whose text holds a line break
    When the event is written
    Then the break is folded to " / "
    And a "folded_breaks" note is recorded

  @R-MON-027
  Scenario: A valid policy edit applies at the next tick without a restart
    Given a running daemon
    When the policy's cooldown is changed to a valid value
    Then the next tick uses the new cooldown
    And the daemon was not restarted

  @R-MON-027
  Scenario: An invalid edit keeps the last good policy and reports the error
    Given a running daemon
    When the policy is edited to be invalid
    Then the last good policy keeps running
    And the "policy_invalid_reload" condition is set
    And the error is written to the system log

  @R-MON-027
  Scenario: A later valid edit clears the invalid reload condition
    Given the "policy_invalid_reload" condition is set
    When the policy is edited to be valid
    Then the condition is cleared

  @R-MON-027
  Scenario: A reload never resets cooldown or cadence clocks
    Given a captain woken 60 seconds ago
    When the policy is reloaded with another change
    Then the captain's cooldown clock is unchanged

  @R-MON-027
  Scenario: A reload that changes a captain's work area resets that captain's state
    Given a captain with state
    When a reload changes the captain's work area
    Then that captain's state is reset

  @R-MON-027
  Scenario: A changed timer applies at the next tick
    Given a running feature timer
    When the timer value is changed by hot reload
    Then the new timer applies at the next tick

  @R-MON-028
  Scenario: Running subagents count toward the working-agent count
    Given a seat with 2 running subagents
    When the working-agent count is computed
    Then the count includes both subagents

  @R-MON-028
  Scenario: A subagent count that cannot be read is unknown and not 0
    Given a seat whose harness has no subagent reader
    When the working-agent count is computed
    Then the subagent count is "unknown"

  @R-MON-028
  Scenario: Waiting subagents count for the gate but not for lane use
    Given a seat with a waiting subagent
    When the lane use and the gate are computed
    Then the gate counts the subagent
    And the lane use does not

  @R-MON-028
  Scenario: Waiting subagents stop counting after the waiting seconds
    Given a waiting subagent older than "subagents.waiting_seconds"
    When the working-agent count is computed
    Then the subagent is not counted

  @R-MON-028
  Scenario: Running subagents count against a seat start at the lane limit
    Given a lane at its limit counting running subagents
    When a seat start is requested
    Then the start is refused

  @R-MON-029
  Scenario: A seat that ends while holding a claim is listed in the next wake
    Given a seat that holds an in_progress claim and whose seat ends
    When the captain's next wake is built
    Then the wake lists "seat_ended_early" with the task id

  @R-MON-029
  Scenario: A seat that idles past the stall limit while holding a claim is listed
    Given an idle seat holding an in_progress claim past "stall.seconds"
    When the captain's next wake is built
    Then the wake lists "seat_ended_early" with the task id

  @R-MON-029
  Scenario: The listing adds no record and no limit of its own
    Given a seat ended early
    When the wake is built
    Then no state record is added for it

  @R-MON-029
  Scenario: A seat with no claim is not listed
    Given a seat that ends while holding no claim
    When the captain's next wake is built
    Then the wake does not list "seat_ended_early"

  @R-MON-030
  Scenario: Features run inside the one service with no switches
    Given a fleet policy
    When the daemon runs
    Then the hygiene and seat watch features run
    And the policy holds no key that switches a feature

  @R-MON-030
  Scenario: Budget features run only when the policy declares pools
    Given a policy with no pools
    When the daemon runs
    Then the "budget_watch" and "budget_check_in" features do not run

  @R-MON-030
  Scenario: A budget-only policy runs no hygiene or seat watch
    Given a budget-only policy
    When the daemon runs
    Then the "hygiene" and "seat_watch" features do not run

  @R-MON-030
  Scenario: Budget watching and the pace check-in have their own timers
    Given a policy with a watch timer of 5 minutes and a check-in timer of 60 minutes
    When the daemon runs for 10 minutes
    Then budget watching has run and the pace check-in has not

  @R-MON-030
  Scenario: A feature that never ran is due at once
    Given a feature with no recorded last start
    When a tick runs
    Then the feature starts

  @R-MON-030
  Scenario: A feature still running when due is skipped
    Given a feature still running when its interval is due
    When a tick runs
    Then "feature_skipped" is logged
    And the feature is not started twice

  @R-MON-030
  Scenario: A feature failure does not stop the daemon or other features
    Given a feature that fails
    When the daemon runs
    Then the failure is logged
    And the other features and the daemon keep running

  @R-MON-030
  Scenario: A feature logs its start and end
    Given a feature that runs
    When it finishes
    Then "feature_start" and "feature_end" are logged with the feature name

  @R-MON-030
  Scenario: A restart keeps the feature schedule
    Given a feature last started 30 minutes before a restart with a 60 minute interval
    When the daemon restarts
    Then the feature is not due until 30 minutes later

  @R-MON-030
  Scenario: A policy holding the removed features key is an old format
    Given a policy holding the key "features"
    When the policy is validated
    Then validation fails as an old format

  @R-MON-031
  Scenario: All checks run on one wake timer
    Given a wake delay of 10 minutes
    When the daemon runs for 30 minutes
    Then the checks ran at each 10 minute tick

  @R-MON-031
  Scenario: A wake is sent only when a check finds something
    Given a tick where no check finds anything
    When the tick finishes
    Then no wake is sent

  @R-MON-031
  Scenario: The cooldown alone limits how often a captain is woken
    Given a cooldown of 300 seconds and reasons present at every tick
    When 10 ticks run within 300 seconds
    Then at most one wake is sent

  @R-MON-031
  Scenario: Routine duties are added every regular duties interval
    Given a regular duties interval of 60 minutes
    When 120 minutes pass
    Then two routine duties wakes are sent

  @R-MON-031
  Scenario: Hang wakes follow the general cooldown with no spacing of their own
    Given a stall wake sent inside the cooldown
    When a blocked reason appears
    Then no wake is sent until the cooldown ends

  @R-MON-033
  Scenario: Memory pressure holds new dispatch
    Given host memory pressure above the dispatch threshold
    When a tick runs with ready work
    Then no work_pending wake is sent
    And the wake lists the hold under "held"

  @R-MON-033
  Scenario: Memory pressure never stops running work
    Given host memory pressure above the heavy run threshold and a running seat
    When a tick runs
    Then no running work is stopped

  @R-MON-033
  Scenario: Heavy runs wait under the higher memory pressure
    Given host memory pressure above the heavy run threshold
    When a heavy run is queued
    Then the heavy run waits

  @R-MON-033
  Scenario: The hold releases after the calm period
    Given a dispatch hold and memory pressure that stays calm for 5 minutes
    When ticks run
    Then the hold is released

  @R-MON-033
  Scenario: Free memory below the host floor holds dispatch
    Given a host_load min_free_gb of 8 and free memory of 4 GB
    When a tick runs with ready work
    Then dispatch is held

  @R-MON-033
  Scenario: A hold lasting 30 minutes is reported to the captain
    Given a dispatch hold that has lasted 30 minutes
    When the captain's next wake is built
    Then the wake carries a report with the host's top memory users

  @R-MON-033
  Scenario: A hold lasting 30 minutes sends the quartermaster an urgent alert
    Given a dispatch hold that has lasted 30 minutes
    When the daemon ticks
    Then the quartermaster is sent an urgent alert

  @R-MON-033
  Scenario: Owner-directed work bypasses the hold
    Given a dispatch hold and an owner-directed task
    When the task is dispatched
    Then the hold does not stop it

  @R-MON-033
  Scenario: A seat of a fleet role bypasses the hold
    Given a dispatch hold and a seat whose role is a fleet role
    When work is dispatched to that seat
    Then the hold does not stop it

  @R-MON-033
  Scenario: No host signal lets dispatch continue with one warning
    Given a host that gives no memory signal
    When ticks run with ready work
    Then dispatch continues
    And one warning is logged

  @R-MON-034
  Scenario: The fleet is full at the working-agent limit during work hours
    Given work hours that include now and a host_load work_hours_max_working of 3 with 3 working agents
    When a tick runs with ready work
    Then the fleet counts as full
    And no work_pending wake is sent

  @R-MON-034
  Scenario: The limit lifts outside work hours
    Given work hours that exclude now and a host_load work_hours_max_working of 3 with 3 working agents
    When a tick runs with ready work
    Then the fleet does not count as full for the limit

  @R-MON-034
  Scenario: An unset limit means no limit
    Given no host_load work_hours_max_working and many working agents during work hours
    When a tick runs
    Then the host load limit does not make the fleet full

  @R-MON-034
  Scenario: The captain is told the fleet is full
    Given a fleet full at the host load limit during work hours
    When a captain wake is built
    Then the wake says the fleet is full

  @R-MON-035
  Scenario: One heavy test run at a time during work hours with the lock
    Given heavy_run_lock true, work hours that include now, and one heavy run running
    When a second heavy run is requested
    Then the second run waits until the first ends

  @R-MON-035
  Scenario: Without the lock heavy runs are not serialized
    Given no heavy_run_lock and one heavy run running
    When a second heavy run is requested
    Then the second run is not made to wait for the lock

  @R-MON-035
  Scenario: The lock does not apply outside work hours
    Given heavy_run_lock true, work hours that exclude now, and one heavy run running
    When a second heavy run is requested
    Then the second run is not made to wait for the lock

  @R-MON-037
  Scenario: Global prepend text is outermost
    Given a policy prompt with a global prepend and a captain prepend
    When a captain wake is rendered
    Then the global prepend comes before the captain prepend

  @R-MON-037
  Scenario: Append text closes the wake with the global text last
    Given a policy prompt with a captain append and a global append
    When a captain wake is rendered
    Then the global append is the last text

  @R-MON-037
  Scenario Outline: Recipient text applies only to that recipient
    Given a policy prompt with a "<recipient>" prepend
    When a wake is rendered for a different recipient
    Then the text is not in the wake

    Examples:
      | recipient     |
      | captain       |
      | quartermaster |
      | admiral       |

  @R-MON-037
  Scenario: An unset or empty prompt value adds nothing
    Given a policy prompt whose prepend is an empty string
    When a wake is rendered
    Then no text is added before the body

  @R-MON-037
  Scenario: A multi-line prompt value is accepted
    Given a policy prompt prepend of two lines
    When the policy is validated
    Then validation passes
    And both lines appear in the wake

  @R-MON-037
  Scenario: A wake keeps at least one pointer to the handling instructions
    Given a policy prompt that sets text on every wake
    When a wake is rendered
    Then the wake keeps at least one pointer to the captain's "Handling a WAKE"

  @R-MON-047
  Scenario: The quartermaster changes a seat's model with the harness's model command
    Given an idle seat whose harness has the model command "/model {model}"
    When the quartermaster changes the seat's model to "fast"
    Then the pane receives the one slash command "/model fast" in its own send
    And the quartermaster reads the pane to confirm the change

  @R-MON-047
  Scenario: The quartermaster changes a seat's effort with the harness's effort command
    Given an idle seat whose harness has the effort command "/effort {effort}"
    When the quartermaster changes the seat's effort to "high"
    Then the pane receives the one slash command "/effort high" in its own send

  @R-MON-047
  Scenario: The quartermaster changes model and effort in two sends
    Given an idle seat whose harness has both commands
    When the quartermaster changes the seat's model and its effort
    Then the two commands go in two separate sends

  @R-MON-047
  Scenario: The quartermaster does not change a working seat
    Given a working seat
    When the quartermaster is to change the seat's model
    Then nothing is sent until the seat is between turns

  @R-MON-048
  Scenario: A captain's worker workspace ids load as a list
    Given a policy whose captain lists the worker workspace ids "w1" and "w2"
    When the policy is validated
    Then validation passes
    And the captain's worker workspace ids are "w1" and "w2"

  @R-MON-048
  Scenario: A single string loads as a list of one and the file is not rewritten
    Given a policy whose captain sets "worker_workspace_label" to the string "alpha"
    When the policy is read
    Then the captain's worker workspace labels are "alpha"
    And the policy file is unchanged

  @R-MON-048
  Scenario: A list key is set from a comma-separated value
    Given a policy with one captain
    When I set "captains.0.worker_workspace_label" to "alpha,beta"
    Then the policy holds the list "alpha" and "beta" under that key

  @R-MON-049
  Scenario: Worker workspaces are every listed id plus every label that resolves
    Given a captain listing the worker workspace id "w1" and the worker workspace label "beta" that herdr resolves to "w7"
    When the captain's worker workspaces are read
    Then they are "w1" and "w7"

  @R-MON-049
  Scenario: The seat watch maps a new seat to the captain whose worker workspaces hold it
    Given two captains with worker workspaces "w1" and "w2" and a captain with the worker label "beta" that resolves to "w7"
    When a new seat appears in "w7"
    Then the seat is mapped to the captain with the label "beta"

  @R-MON-049
  Scenario: The hang watch assigns a seat in any worker workspace to its captain
    Given a captain with the worker workspaces "w1" and "w7"
    When a seat in "w7" stalls
    Then the stall is reported in that captain's wake

  @R-MON-050
  Scenario: A worker workspace claimed by two captains is an error for those captains only
    Given captains "one", "two", and "three" where "one" and "two" both list the worker workspace "w1"
    When the daemon runs a tick
    Then "one" and "two" each get an error decision naming both
    And "three" is woken as usual
    And the seat watch keeps its lease

  @R-MON-050
  Scenario: A conflicted captain skips its no-idle and missing-captain checks
    Given captains "one" and "two" that both list the worker workspace "w1"
    When the daemon runs a tick
    Then neither captain gets a no-idle check or a missing-captain check

  @R-MON-050
  Scenario: A captain name found in two of its workspaces stops only that captain's tick
    Given a captain "one" whose name is found in two of its listed workspaces and a healthy captain "two"
    When the daemon runs a tick
    Then "one" gets an error decision naming both workspaces
    And "two" is woken as usual

  @R-MON-051
  Scenario: A captain workspace label that no herdr workspace carries is skipped with a note
    Given a captain listing the labels "alpha" and "gone" and only a herdr workspace labeled "alpha"
    When the daemon runs a tick
    Then the wake carries a warning naming "gone"
    And the captain is looked up in "alpha"

  @R-MON-051
  Scenario: A worker label that no herdr workspace carries is skipped with a note
    Given a captain listing the worker labels "beta" and "gone" and only a herdr workspace labeled "beta"
    When the daemon runs a tick
    Then the wake carries a warning naming "gone"
    And the workers of "beta" are still watched

  @R-MON-052
  Scenario: An unreadable workspace list is a visible note, never a silent undercount
    Given a captain with a worker label and a herdr whose workspace list cannot be read
    When the backend usage view is read
    Then the view notes that the workspace list could not be read
    And the view does not report a lower count without saying so

  @R-MON-052
  Scenario: A seat-start chooser with no warning channel refuses on an unreadable list
    Given a captain with a worker label, a backend with an allocation for the fleet, and an unreadable workspace list
    When a seat start is checked with no warning channel
    Then the start is refused

  @R-MON-052
  Scenario: The no-idle check is skipped with a note while the list is unreadable
    Given a captain with a worker label and a herdr whose workspace list cannot be read
    When the daemon runs a tick
    Then the captain's no-idle check is skipped with a note

  @R-MON-053
  Scenario: The seat watch reconciles when its workspace map changes
    Given a running seat watch and a live seat that its captain does not yet list
    When a worker label starts to resolve to the seat's workspace
    Then the seat watch watches that seat

  @R-MON-048
  Scenario: A value repeated within one list key is refused on set
    Given a policy with one captain
    When I set "captains.0.worker_workspace_id" to "w1,w1"
    Then the command fails and names the repeated value
    And the policy is unchanged

  @R-MON-049
  Scenario: A captain found in none of its listed workspaces is missing and names every workspace
    Given a captain listing the workspaces "alpha" and "beta" with no seat of its name in either
    When the daemon runs a tick
    Then the captain is missing
    And the "captain_missing" detail names "alpha" and "beta"

  @R-MON-049
  Scenario: A pending sweep ends when the captain is listed in any resolved workspace
    Given a pending saved message for a captain listing the workspaces "alpha" and "beta" and the captain listed only in "beta"
    When the daemon sweeps pending messages
    Then the sweep ends and the saved message is dropped
