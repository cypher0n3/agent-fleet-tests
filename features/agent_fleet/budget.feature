Feature: Budget
  As a quartermaster
  I want one budget tool that records, reads, paces, and enforces each usage pool
  So that spending follows the operator's words and the right agents hear about every limit

  @R-BUD-001
  Scenario: One tool offers every budget subcommand
    Given the fleet-budget tool
    When I ask it for its subcommands
    Then it lists add, end, list, check-in, watch, window, and hints

  @R-BUD-001
  Scenario: The tool takes its fleet from the environment and has no fleet switch
    Given FLEET_MONITOR_FLEET names the quartermaster's fleet
    When I run fleet-budget list with a fleet switch
    Then the exit code is 2

  @R-BUD-001
  Scenario: A bad policy ends in exit 16
    Given a quartermaster policy that is not valid
    When I run fleet-budget check-in
    Then the exit code is 16

  @R-BUD-002
  Scenario: Pools are declared once in the quartermaster's policy
    Given the quartermaster's policy declares a pool
    When I run fleet-budget check-in
    Then the pool appears in the document once

  @R-BUD-002
  Scenario: Two policies that declare pools are an error naming the candidates
    Given two fleet policies that each declare budget.pools
    When I run fleet-budget check-in
    Then the error names both candidate policies

  @R-BUD-002
  Scenario: A budget-only policy serves a host with no fleet
    Given a policy with a non-empty quartermasters list, no captains, and no admiral
    When I run fleet-budget list
    Then the command succeeds with exit 0

  @R-BUD-002
  Scenario: A budget.grants key in the policy is refused
    Given a policy that sets budget.grants
    When I run fleet-budget check-in
    Then the error names fleet-budget add grant

  @R-BUD-003
  Scenario: A pool is a member match on name pattern and harness
    Given a pool whose member entry has a name_pattern and a harness
    When a seat matches both keys
    Then the seat is a member of the pool
    When a seat matches only the name_pattern
    Then the seat is not a member of the pool

  @R-BUD-003
  Scenario: A pool whose members match only fleet-role seats is coordination only
    Given a pool whose members match only captain and quartermaster seats
    When I run fleet-budget check-in
    Then the pool is treated as coordination only

  @R-BUD-003
  Scenario: coordination_only cannot be set
    Given a pool declaration that sets coordination_only
    When the policy is read
    Then the policy is refused

  @R-BUD-004
  Scenario: A written record is appended to the record store with an id
    Given an empty record store and a percent pool
    When the operator adds a target of 80 for the pool
    Then the store holds one record whose id starts with the pool and the type
    And the record is appended in write order

  @R-BUD-004
  Scenario: A new record supersedes the active record of the same pool and type
    Given an active target of 80 for a pool
    When the operator adds a target of 70 for the pool
    Then list shows only the new target
    And list --all shows both records
    And the add result carries a dropped note naming the old id

  @R-BUD-004
  Scenario: An expired record is no longer listed
    Given a hold record whose until time has passed
    When I run fleet-budget list
    Then the hold is not shown
    And list --all still shows it

  @R-BUD-004
  Scenario: A target above 100 is refused on a money pool
    Given a money pool
    When the operator adds a target of 120 with the user's words
    Then the add is refused

  @R-BUD-004
  Scenario: A target above 100 on a percent pool needs the user's words
    Given a percent pool that is not money
    When the operator adds a target of 120 without --source text
    Then the add is refused
    When the operator adds a target of 120 with --source text
    Then the record is stored with the value 120

  @R-BUD-005
  Scenario: A record carries the operator's words as its source
    Given a percent pool
    When the operator adds a target of 80 with --source "keep it under four fifths"
    Then the stored record's source text is that sentence on one line

  @R-BUD-005
  Scenario: A caller outside herdr may omit the source and gets the command line as source
    Given a caller outside herdr and a percent pool
    When it adds a hold with neither source flag
    Then the source is operator command line
    And the result carries defaulted notes

  @R-BUD-005
  Scenario: A pane caller that omits both source flags is refused
    Given the quartermaster's pane and a percent pool
    When it adds a hold with neither --source nor --quartermaster-call
    Then the add is refused

  @R-BUD-006
  Scenario: The quartermaster may record a hold
    Given a caller whose pane is the quartermaster's pane
    When it adds a hold with --quartermaster-call
    Then the record is stored with set_by role quartermaster

  @R-BUD-006
  Scenario: Any other pane is refused with exit 10
    Given a caller whose pane is not a holder's pane
    When it adds a hold
    Then the exit code is 10
    And the message says budget decisions belong to the quartermaster and names the holders

  @R-BUD-006
  Scenario: A cap on a pool is the operator's alone
    Given the quartermaster's pane
    When it adds a cap
    Then the add is refused

  @R-BUD-006
  Scenario: A target on a money pool is the operator's alone
    Given the quartermaster's pane and a money pool
    When it adds a target
    Then the add is refused

  @R-BUD-006
  Scenario: With no quartermasters list the admiral then the captain holds the record rights
    Given a policy with no quartermasters list and an admiral
    When the admiral's pane adds a hold
    Then the record is stored

  @R-BUD-007
  Scenario: A caller outside herdr is the operator and is allowed
    Given HERDR_PANE_ID is unset
    When I add a target for a percent pool
    Then the record is stored with set_by role operator

  @R-BUD-007
  Scenario: The guard refuses when herdr cannot be reached
    Given a pane caller and an unreachable herdr
    When it adds a hold
    Then the add is refused

  @R-BUD-007
  Scenario: A trailing percent sign is normalized with a note
    Given a percent pool
    When the operator adds a target of "80%"
    Then the value stored is 80
    And the result carries a normalized note

  @R-BUD-007
  Scenario: An unknown pool is an error naming the candidates
    Given the declared pools alpha and beta
    When the operator adds a target for the pool gamma
    Then the error names alpha and beta
    And nothing is written

  @R-BUD-007
  Scenario: End appends a record that supersedes the old one with until now
    Given an active hold
    When the operator ends it by id
    Then the store gains a record with supersedes set to the hold's id
    And the hold is no longer listed

  @R-BUD-007
  Scenario: Ending a grant sets its status to revoked
    Given an active grant
    When the operator ends the grant
    Then the grant's status is revoked

  @R-BUD-007
  Scenario: A grant outside 1 to 100 on a percent pool is refused
    Given a percent pool
    When the operator adds a grant of 150 with an until time in the future
    Then the add is refused

  @R-BUD-007
  Scenario: A grant whose until is not in the future is refused
    Given a percent pool
    When the operator adds a grant of 10 with an until time in the past
    Then the add is refused

  @R-BUD-008
  Scenario: A window whose reset moved with the same start is drift
    Given a previous reading and a new reading whose resets_at moved while start is unchanged
    When I run fleet-budget window for the pool
    Then drift is moved
    And window_drift is logged once

  @R-BUD-008
  Scenario: A window whose start moved later before the reset is an early reset
    Given a new reading whose start moved later by more than the tolerance before the previous resets_at
    When I run fleet-budget window for the pool
    Then early_reset is true
    And drift is none

  @R-BUD-008
  Scenario: A window with zero usage that started within 15 minutes is pending-start
    Given a reading with usage 0 and a start 10 minutes before the read time
    When I run fleet-budget window for the pool
    Then state is pending-start

  @R-BUD-009
  Scenario: A stale meter shows its last reading and is never zero
    Given a pool whose last readable reading is older than 1800 seconds
    When I run fleet-budget check-in
    Then the pool status is stale
    And its used value is the last readable value
    And the command exits 1

  @R-BUD-009
  Scenario: A pool that never had a reading is unknown with no used value
    Given a pool with no readable reading
    When I run fleet-budget check-in
    Then the pool status is unknown
    And the pool entry has no used key

  @R-BUD-009
  Scenario: The first stale run of a day alerts the quartermaster once
    Given a pool whose meter is stale
    When the watch runs twice on the same local day
    Then the quartermaster gets one meter_stale alert

  @R-BUD-010
  Scenario: The quartermaster may not set a meter command off the allowlist
    Given an empty allowlist
    When the quartermaster's pane sets a meter command
    Then the refusal says the meter command is not on the allowlist and the operator sets it
    And the policy is unchanged

  @R-BUD-010
  Scenario: The operator may set any meter command
    Given an empty allowlist
    When the operator sets a meter command
    Then the policy holds the command
    And a meter_command line is logged

  @R-BUD-010
  Scenario: A meter is reported down only after three failed reads
    Given a meter that fails on every read
    When the watch runs twice
    Then the pool is not marked down
    When the watch runs a third time
    Then meter_down is logged and the quartermaster is told once

  @R-BUD-010
  Scenario: The first good reading after an outage clears the down mark
    Given a pool marked down
    When the meter gives a good reading
    Then meter_up is logged and the quartermaster is told

  @R-BUD-011
  Scenario: The day line starts again at local midnight
    Given a percent pool with a target and a reading taken after local midnight
    When I run fleet-budget check-in
    Then the day target and the mark are computed from the last local midnight

  @R-BUD-011
  Scenario: Hours inside quiet hours carry no weight in the line
    Given a percent pool and quiet_hours that cover part of the day
    When I run fleet-budget check-in
    Then the mark does not rise during the quiet hours

  @R-BUD-011
  Scenario: A target may be due before the reset
    Given a target with a due time earlier than the reset minus 30 minutes
    When I run fleet-budget check-in
    Then the pool's due is that earlier time

  @R-BUD-011
  Scenario: With no due time the target is due at the reset minus 30 minutes
    Given a target with no due time
    When I run fleet-budget check-in
    Then the pool's due is 30 minutes before resets_at

  @R-BUD-012
  Scenario: A projection under one hour of baseline is unknown
    Given readings spanning less than one hour
    When I run fleet-budget check-in
    Then the pool shows projection unknown
    And it has no rate_per_hour and no projected

  @R-BUD-012
  Scenario: A baseline under three hours states its length
    Given readings spanning two hours
    When I run fleet-budget check-in
    Then the pool shows baseline_hours of 2

  @R-BUD-012
  Scenario: The projected range allows for the meter's step
    Given a meter step of 1 and a rise of 6 points over three hours
    When I run fleet-budget check-in
    Then the low rate is 5 over 3 and the high rate is 7 over 3 points per hour

  @R-BUD-013
  Scenario: A check-in reports every pool and every active record
    Given two declared pools and two active records
    When I run fleet-budget check-in
    Then the document holds generated_at, both records, and one entry per pool in policy order

  @R-BUD-013
  Scenario: A check-in writes the pace result file
    Given a declared pool
    When I run fleet-budget check-in
    Then the pace result file of kind agent-fleet-pace holds the same document

  @R-BUD-013
  Scenario: A pool with flags names the first flag
    Given a pool whose usage is over pace
    When I run fleet-budget check-in
    Then the pool's flags list over_pace
    And its flag is over_pace

  @R-BUD-014
  Scenario: A watch alerts once per window
    Given a pool past its day line
    When the watch runs twice in the same window
    Then the stop alert is sent once

  @R-BUD-014
  Scenario: A watch that cannot take the lock gives a note and exits 0
    Given the watch lock is held
    When I run fleet-budget watch
    Then the result carries a skipped_locked note
    And the exit code is 0

  @R-BUD-014
  Scenario: A dry run decides but sends and writes nothing
    Given a pool past its day line
    When I run fleet-budget watch --dry-run
    Then the output lists the stop alert with its would-be recipients
    And no seat is prompted and no note is sent
    And budget-watch.yaml and the record store are unchanged

  @R-BUD-014
  Scenario: A dry run marks an alert already sent today
    Given a stop alert whose marker is set today
    When I run fleet-budget watch --dry-run
    Then the listed stop alert has already_sent true

  @R-BUD-014
  Scenario: A blocked alert is sent again at the next tick
    Given an alert whose delivery was blocked
    When the watch runs at the next tick
    Then the alert is sent again

  @R-BUD-015
  Scenario: A stop reaches working member seats, their captains, and the quartermaster
    Given a pool past its day line with one working member seat
    When the watch runs
    Then the seat receives the worker text
    And its captain receives the stop text
    And the quartermaster receives the recipients and outcomes

  @R-BUD-015
  Scenario: The worker text tells the seat to finish its unit
    Given a stop for a pool
    When the worker text is read
    Then it says it is not the operator
    And it tells the seat to finish its current unit, take nothing new, then close

  @R-BUD-015
  Scenario: A seat of a fleet role is never counted as a working member seat
    Given a pool whose members include a captain seat that is working
    When the watch stops the pool
    Then the captain seat is not counted as a working member seat
    And it gets no worker text

  @R-BUD-015
  Scenario: A new day line differing by 0.5 points arms a new stop
    Given a stop marker kept at a day line of 50
    When the day line becomes 50.5 and the watch runs
    Then a new stop is sent

  @R-BUD-016
  Scenario: A jump over jump_points is told to the quartermaster and captains of working members
    Given a jump_points of 5 and a reading 8 points above the last sample
    When the watch runs
    Then a jump is logged with pool, from, to, and minutes
    And the quartermaster and the captains of working member seats are told
    And no stop is sent

  @R-BUD-016
  Scenario: A coordination-only pool past its line gets a floor report to the quartermaster alone
    Given a coordination-only pool at or past its day line
    When the watch runs
    Then the quartermaster alone gets a floor report with usage, the day line, the target, and the projected range
    And no stop is sent

  @R-BUD-016
  Scenario: A pool that spills to an amount pool alerts once at 100
    Given a percent pool with spills_to at 100 and a working seat on a listed model
    When the watch runs twice
    Then spill is logged once for the window
    And the seat's captain and the quartermaster are told

  @R-BUD-016
  Scenario: An early reset with earlier usage is told to the quartermaster
    Given a previous sample above 0 and a reading that shows an early reset
    When the watch runs
    Then early_reset is logged with used_before, and the quartermaster is told

  @R-BUD-016
  Scenario: An early reset after zero usage sends nothing
    Given a previous sample at 0 and a reading that shows an early reset
    When the watch runs
    Then nothing is sent and no marker is set

  @R-BUD-016
  Scenario: A window end logs the unused share and sends to nobody
    Given a previous sample with target 80 and used 70 and a new window
    When the watch runs
    Then window_end is logged with short 10
    And no recipient is told

  @R-BUD-016
  Scenario: Amount pools alert at each alert share of the budget
    Given an amount pool with a cap and amount_alert_percents 50 and 90
    When the spend passes 50 percent of the cap
    Then an amount alert is told to the quartermaster once for the window

  @R-BUD-017
  Scenario: A failed tick keeps an outage open
    Given a meter marked down
    When further reads fail
    Then the pool stays marked down and nothing more is sent

  @R-BUD-017
  Scenario: A tick that fails before sending saves the pool state as at tick start
    Given a tick that fails before its alerts are sent
    When the watch state is read
    Then the pool state equals its state at tick start

  @R-BUD-017
  Scenario: The watch state holds no alert text and no delivery record
    Given a watch that sent an alert
    When I read budget-watch.yaml
    Then it holds last_sample, markers, and counts only
    And no alert text

  @R-BUD-018
  Scenario: A matching hold denies the seat with the hold id
    Given an active hold that matches the seat's name, model, and effort
    When I run notional-gate for the seat
    Then the decision is a denial
    And the reason names the hold id and its expiry or standing

  @R-BUD-018
  Scenario: An active grant replaces the reserve for the line
    Given an active grant of 10 points on the pool and a reading below the grant line
    When I run notional-gate for a seat that is cheap
    Then the decision allows the seat

  @R-BUD-018
  Scenario: A model outside allowed_models is denied
    Given a pool whose allowed_models omit the seat's model
    When I run notional-gate for the seat
    Then the decision is a denial

  @R-BUD-018
  Scenario: The gate accepts usage above 100
    Given a reading of 105 percent and an active grant with room
    When I run notional-gate for a seat
    Then the reading is accepted

  @R-BUD-018
  Scenario: The output carries the cost hint when one exists
    Given an active cost hint for the seat's model
    When I run notional-gate for the seat
    Then the output carries cost_hint

  @R-BUD-019
  Scenario: A blocked task is not counted as a running seat
    Given a notional task tagged for the pool whose status is blocked
    When the burn check counts running seats
    Then the blocked task is not counted

  @R-BUD-019
  Scenario: An in_progress or in_review task is counted
    Given notional tasks tagged for the pool that are in_progress and in_review
    When the burn check counts running seats
    Then both are counted

  @R-BUD-020
  Scenario: A seat start is refused by a matching hold
    Given an active hold that matches the agent and the fleet
    When I launch the seat
    Then the exit is budget_refused 15
    And the message names the pool and the hold id with its expiry or standing

  @R-BUD-020
  Scenario: A model outside allowed_models refuses the start
    Given a pool whose allowed_models omit the agent's model
    When I launch the seat
    Then the exit is budget_refused 15
    And the message names the allowed models and efforts

  @R-BUD-020
  Scenario: A seat entry with no model counts as outside the list
    Given a pool with allowed_models and an agent entry with no model
    When I launch the seat
    Then the exit is budget_refused 15

  @R-BUD-020
  Scenario: With no pool declared nothing is checked
    Given a quartermaster policy that declares no pool
    When I launch the seat
    Then the budget check does not refuse the start

  @R-BUD-020
  Scenario: The operator outside herdr may override with a warning
    Given a refusing hold and a caller outside herdr
    When I launch the seat with --budget-override
    Then the seat starts
    And the result carries a warning and a budget_override event is logged

  @R-BUD-020
  Scenario: A pane caller that passes the override is refused
    Given a refusing hold and a pane caller
    When I launch the seat with --budget-override
    Then the start is refused

  @R-BUD-020
  Scenario: A dry run reports the refusal and starts nothing
    Given a refusing hold
    When I launch the seat as a dry run
    Then the refusal is reported
    And no seat is started

  @R-BUD-021
  Scenario: Hints show a recorded cost hint first
    Given an active cost_hint of 4 points per hour for a model
    When I run fleet-budget hints for the pool
    Then the model shows 4 with source record

  @R-BUD-021
  Scenario: Hints show the learned median of the last ten burns
    Given no cost_hint record and a stored burn list for a model
    When I run fleet-budget hints for the pool
    Then the model shows the median of the last ten burns with source learned

  @R-BUD-021
  Scenario: With no hint the tool says so and does not estimate
    Given no cost_hint record and no stored burn for a model in cheap_models
    When I run fleet-budget hints for the pool
    Then the model is reported with no hint

  @R-BUD-021
  Scenario: A shared pool has only recorded hints
    Given a shared pool with a stored burn list and no cost_hint record
    When I run fleet-budget hints for the pool
    Then no learned hint is shown

  @R-BUD-022
  Scenario: A free reset gives the quartermaster an early notice with a proposed plan
    Given a reading with resets_available above 0 and no reset_plan
    When the watch runs
    Then the quartermaster gets a reset_available notice with a proposed plan
    And the normal line holds

  @R-BUD-022
  Scenario: A reset_plan holds the user's plan and pace follows it
    Given a reset_plan with reset_at later than now
    When I run fleet-budget check-in
    Then the pool's reset_plan shows reset_at and the user's words
    And the line runs to reset_at

  @R-BUD-022
  Scenario: A reset_plan needs the user's words and a future time
    Given a percent pool
    When I add a reset-plan with --at in the past
    Then the add is refused
    When I add a reset-plan with --at in the future and no source text
    Then the add is refused

  @R-BUD-022
  Scenario: A reading that shows the reset used closes the plan
    Given an active reset_plan and a reading whose resets_available fell
    When the watch runs
    Then the plan is closed and reset_used is logged
    And the window the meter reports is the window in force

  @R-BUD-022
  Scenario: A plan whose reset time passed unused is overdue
    Given a reset_plan whose reset_at has passed and no reading shows the reset used
    When the watch runs
    Then a reset_overdue urgent note goes to the quartermaster once for the window

  @R-BUD-023
  Scenario: A percent pool at 99 warns the quartermaster once
    Given a percent pool at 99 percent
    When the watch runs twice in the window
    Then one near_full urgent note goes to the quartermaster

  @R-BUD-023
  Scenario: A high projection that reaches 100 before the reset warns
    Given a high projection of 100 before resets_at
    When the watch runs
    Then a near_full urgent note goes to the quartermaster

  @R-BUD-023
  Scenario: A pool at 100 warns again and the watch kills no seat process
    Given a percent pool at 100 percent
    When the watch runs
    Then a full urgent note goes to the quartermaster
    And the watch kills no process of any seat

  @R-BUD-024
  Scenario Outline: Each budget alert has its level
    Given the budget alert <alert> is raised
    When its level is read
    Then the level is <level>

    Examples:
      | alert           | level     |
      | breach          | emergency |
      | near_full       | urgent    |
      | full            | urgent    |
      | reset_overdue   | urgent    |
      | reset_available | fyi       |
      | jump            | fyi       |

  @R-BUD-024
  Scenario: reset_used is an internal marker with a system log line
    Given a reading that shows a free reset used
    When the watch runs
    Then a reset_used marker is set and a reset_used line is logged
    And no notification is sent

  @R-BUD-025
  Scenario: A percent pool past 101 is a breach
    Given a percent pool at 101.5 percent with no authorized overage
    When the watch runs
    Then a breach is logged
    And an emergency note goes to the quartermaster
    And a decision-log question is added that blocks system:budget:<pool>

  @R-BUD-025
  Scenario: Usage past the pace line is not a breach
    Given a percent pool past its pace line and below 100 percent
    When the watch runs
    Then no breach is logged

  @R-BUD-025
  Scenario: Usage past the day line is a stop and not a breach
    Given a percent pool past its day line and below 100 percent
    When the watch runs
    Then a stop is sent
    And no breach is logged

  @R-BUD-025
  Scenario: An amount pool past its cap is a breach
    Given an amount pool whose spend passes its cap
    When the watch runs
    Then the amount_stop is sent and the same decision-log question is added

  @R-BUD-017
  Scenario: A pool whose watch has not run is reported stale
    Given a pool whose watch last ran three budget-watch intervals ago
    When the pool status is read
    Then the pool shows status stale with reason watch_not_running
    And the report gives the pool's last_run

  @R-BUD-026
  Scenario: A distinct audience note is printed once across ticks
    Given a watch whose audience gives the note "workspace label gone is not in the herdr workspace list"
    When the watch runs on two ticks
    Then the note is reported on the first tick
    And the note is not reported on the second tick

  @R-BUD-026
  Scenario: A note that comes back after a tick without it is reported again
    Given a watch whose audience note appears, disappears, and appears again on three ticks
    When the watch runs on the three ticks
    Then the note is reported on the first and third ticks only
