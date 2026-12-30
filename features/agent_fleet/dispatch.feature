Feature: Dispatch
  As a captain
  I want one dispatch command and a queue in the monitor state
  So that work reaches idle seats within the fleet's limits and nothing is lost when a limit holds

  @R-DISP-001
  Scenario: Dispatch takes a task and a seat target
    Given a pending task and an idle worker seat
    When I run fleet-dispatch with the task id and the seat name
    Then the command reports the task for that seat

  @R-DISP-001
  Scenario: Dispatch takes a lane target written with a plus sign
    Given a pending task and a lane with an idle peer
    When I run fleet-dispatch with the task id and the lane written +<lane>
    Then the command reports the task for that lane

  @R-DISP-001
  Scenario: A seat name is matched ignoring case
    Given a pending task and an idle worker seat named in mixed case
    When I run fleet-dispatch with the seat name in lower case
    Then the task is dispatched to that seat

  @R-DISP-002
  Scenario: A task whose dependencies are unmet is held
    Given a pending task that depends on a task that is not done
    When I run fleet-dispatch for it
    Then the holds list names dependencies_unmet

  @R-DISP-002
  Scenario: A target that is not idle is held
    Given a pending task and a worker seat that is working
    When I run fleet-dispatch for it
    Then the holds list names target_not_idle

  @R-DISP-002
  Scenario: A lane with no ready peer is held
    Given a pending task and a lane whose peers are all working
    When I run fleet-dispatch for it
    Then the holds list names target_not_idle

  @R-DISP-002
  Scenario: A full fleet inside work hours is held
    Given the time is inside work_hours
    And the working count is at host_load.work_hours_max_working
    When I run fleet-dispatch for a pending task and an idle seat
    Then the holds list names fleet_full

  @R-DISP-002
  Scenario: A full fleet outside work hours is not held
    Given the time is outside work_hours
    And the working count is at host_load.work_hours_max_working
    When I run fleet-dispatch for a pending task and an idle seat
    Then the holds list does not name fleet_full

  @R-DISP-002
  Scenario: A memory-pressure hold holds dispatch
    Given the memory-pressure hold is dispatch
    When I run fleet-dispatch for a pending task and an idle seat
    Then the holds list names pressure_hold

  @R-DISP-002
  Scenario: A heavy run is held while another heavy run holds the lock
    Given the time is inside work_hours and host_load.heavy_run_lock is true
    And another heavy run holds the heavy-run lock
    When I run fleet-dispatch with --heavy for a pending task and an idle seat
    Then the holds list names heavy_run

  @R-DISP-002
  Scenario: A heavy run is held when CPU pressure is above 50
    Given the CPU some avg60 is above 50
    When I run fleet-dispatch with --heavy for a pending task and an idle seat
    Then the holds list names heavy_run

  @R-DISP-002
  Scenario: A backend with no spare thread is held
    Given the target seat runs on a backend with no spare thread under the fleet's limit
    When I run fleet-dispatch for a pending task and that seat
    Then the holds list names backend_full

  @R-DISP-002
  Scenario: An active hold record for the seat holds the budget gate
    Given an active hold record that matches the seat
    When I run fleet-dispatch for a pending task and that seat
    Then the holds list names budget_hold

  @R-DISP-002
  Scenario: A stop marker for the pool holds the budget gate
    Given a stop marker set for the seat's pool for the local date and the window in force
    When I run fleet-dispatch for a pending task and that seat
    Then the holds list names budget_hold

  @R-DISP-002
  Scenario: Every failing check is listed together
    Given a pending task with unmet dependencies and a seat that is working
    When I run fleet-dispatch for it
    Then the holds list names dependencies_unmet and target_not_idle

  @R-DISP-003
  Scenario: With every check passing an idle target is started and sent in one step
    Given a pending task with its dependencies met and an idle worker seat and no limit holding
    When I run fleet-dispatch for it
    Then the task is in_progress with the seat as actor and assignee
    And the task text is sent to the seat through safe send
    And the outcome is dispatched

  @R-DISP-003
  Scenario: A lane task is claimed by the first ready peer in name order
    Given a pending task and a lane whose ready peers are bravo and alpha
    When I run fleet-dispatch for the lane
    Then the history actor is alpha
    And the assignee is the lane

  @R-DISP-003
  Scenario: An uncertain send leaves the task in progress with a sending item
    Given a pending task and an idle worker seat and no limit holding
    And the send to the seat gives an uncertain result
    When I run fleet-dispatch for it
    Then the task stays in_progress
    And a sending queue item is stored with the saved message id

  @R-DISP-003
  Scenario: An unconfirmed send is reported and never retried
    Given a pending task and an idle worker seat and no limit holding
    And a prompt opens in the pane after the send
    When I run fleet-dispatch for it
    Then the task stays in_progress
    And a sending queue item is stored with unconfirmed set to true
    And the unconfirmed send is reported to the captain and the owner
    And the daemon does not retry that item

  @R-DISP-003
  Scenario: Any other send failure puts the task back to pending and queues it
    Given a pending task and an idle worker seat and no limit holding
    And the send to the seat fails with a result that is neither uncertain nor unconfirmed
    When I run fleet-dispatch for it
    Then the task is pending again and its claim has ended
    And the task is queued

  @R-DISP-004
  Scenario: A limit that holds queues the task and does not refuse it
    Given a pending task and a fleet that is full
    When I run fleet-dispatch for it
    Then the outcome is queued
    And the holds list is shown
    And the exit code is 0

  @R-DISP-004
  Scenario: An unknown task is refused as a usage error
    Given a board with no task of the given id
    When I run fleet-dispatch with that id
    Then the exit code is 2
    And the error code is task_not_found
    And nothing is changed

  @R-DISP-004
  Scenario: A task that is not pending is refused as a usage error
    Given a task whose status is in_progress
    When I run fleet-dispatch for it
    Then the exit code is 2
    And the error code is task_not_pending and names the status
    And nothing is changed

  @R-DISP-004
  Scenario: A target that is no worker seat and no lane is refused
    Given a pending task
    When I run fleet-dispatch with a target that is no worker seat and no lane with peers
    Then the exit code is 2
    And the error code is target_unknown and lists the valid targets
    And nothing is changed

  @R-DISP-005
  Scenario: A queued item is kept in the monitor state and names its target
    Given a pending task and a fleet that is full
    When I run fleet-dispatch for it and the seat
    Then the queue key of the monitor state holds one item for the task
    And the item names the seat as its target
    And no tracked file is changed

  @R-DISP-005
  Scenario: A repeated call replaces the target and keeps queued_at
    Given a task queued for one seat
    When I run fleet-dispatch for the same task and another seat
    Then the task still has one queue item
    And the item names the other seat
    And its queued_at is unchanged

  @R-DISP-005
  Scenario: A queued item whose task is no longer pending is dropped
    Given a task queued for a seat
    And the task is then set to done
    When the daemon drains the queue
    Then the item is removed and a queue_drop line with cause task_changed is logged

  @R-DISP-005
  Scenario: A queued item whose target left the agents map is dropped
    Given a task queued for a seat
    And the seat is then removed from the agents map
    When the daemon drains the queue
    Then the item is removed and a queue_drop line with cause target_removed is logged

  @R-DISP-005
  Scenario: The drain starts the dispatch step for a queued item
    Given a task queued for a seat that is now idle and no limit holds
    When the daemon drains the queue at a tick
    Then the item moves from queued to sending

  @R-DISP-005
  Scenario: A sending item whose saved message is still ambiguous is retried
    Given a sending item that is not unconfirmed and whose saved message is still ambiguous
    When the daemon drains the queue at a tick
    Then the item stays sending
    And the drain retries the saved message

  @R-DISP-005
  Scenario: A sending item whose message was delivered is removed
    Given a sending item whose saved message was delivered
    When the daemon drains the queue at a tick
    Then the item is removed and a queue_sent line is logged

  @R-DISP-005
  Scenario: A sending item whose message was not delivered goes back to queued
    Given a sending item whose saved message was not delivered
    When the daemon drains the queue at a tick
    Then the item is queued again
    And the task is pending again

  @R-DISP-006
  Scenario: The daemon sends the queued item of an idle target when every limit allows
    Given a task queued for a seat that is now idle and no limit holds
    When the daemon drains the queue at a tick
    Then the task is sent to the seat
    And a queue_sent line is logged

  @R-DISP-006
  Scenario: The lowest priority number goes first
    Given two items queued for one idle seat with priorities 3 and 1
    When the daemon drains the queue at a tick
    Then the item with priority 1 is sent first
    And the other item stays queued because a target takes at most one item per tick

  @R-DISP-006
  Scenario: Within one priority the oldest item goes first
    Given two items of equal priority queued for one idle seat, the first queued earlier
    When the daemon drains the queue at a tick
    Then the earlier item is sent

  @R-DISP-006
  Scenario: A lane item goes to an idle peer of the lane
    Given a task queued for a lane with one idle peer
    When the daemon drains the queue at a tick
    Then the task is sent to the idle peer

  @R-DISP-006
  Scenario: An item that fails a check never blocks an item for another target
    Given an item for a seat that is working and an item for an idle seat
    When the daemon drains the queue at a tick
    Then the item for the idle seat is sent
    And the item for the working seat stays queued

  @R-DISP-006
  Scenario: A queued heavy run starts once the running one ends
    Given a heavy run queued while another heavy run holds the lock
    When the running heavy run ends and the daemon drains the queue
    Then the queued heavy run is sent

  @R-DISP-007
  Scenario: Owner-directed work bypasses the memory-pressure hold
    Given a task that holds directed_by and the memory-pressure hold is dispatch
    When I run fleet-dispatch for it and an idle seat
    Then the holds list does not name pressure_hold
    And the task is dispatched

  @R-DISP-007
  Scenario: Owner-directed work bypasses the budget gate
    Given a task that holds directed_by and an active hold record that matches the seat
    When I run fleet-dispatch for it and that seat
    Then the holds list does not name budget_hold

  @R-DISP-007
  Scenario: Owner-directed work still meets every other check
    Given a task that holds directed_by and a fleet that is full inside work_hours
    When I run fleet-dispatch for it and an idle seat
    Then the holds list names fleet_full
    And the outcome is queued

  @R-DISP-007
  Scenario: Priority 0 work is sent first
    Given items queued for one idle seat with priorities 0 and 2
    When the daemon drains the queue at a tick
    Then the priority 0 item is sent first

  @R-DISP-008
  Scenario: A work-pending wake reports the queue count
    Given the queue holds 2 items and ready work exists
    When the captain is woken for work_pending
    Then the wake says "fleet full: 2 queued"
    And it does not prompt more dispatch

  @R-DISP-008
  Scenario: Work with no dispatched task is flagged in the captain's wake
    Given a seat that is working while no in_progress task names it as claimant
    When the captain's wake is built
    Then the wake carries the warning undispatched_work
    And the warning is not a wake reason

  @R-DISP-008
  Scenario: A lane peer counts as the claimant of a lane task
    Given a lane peer that is working an in_progress task claimed by its lane
    When the captain's wake is built
    Then the wake carries no undispatched_work warning for that peer

  @R-DISP-009
  Scenario: Dispatch with --goal sends the task whole as the goal command
    Given a target whose harness has a goal record and a task text with line breaks
    When I run fleet-dispatch with --goal
    Then the sent line is the goal command followed by the task text
    And the line breaks are kept
    And the text has no TASK: prefix or header

  @R-DISP-009
  Scenario: A harness with no goal record gets the plain prompt with a note
    Given a target whose harness has no goal record
    When I run fleet-dispatch with --goal
    Then the plain TASK: prompt is sent
    And the result carries a goal_unsupported note naming the harness
    And the task is not refused

  @R-DISP-009
  Scenario: A queued --goal item is sent as a goal when drained
    Given a task queued with --goal for a harness that has a goal record
    When the daemon drains the queue and the target is idle
    Then the task is sent as a goal
