Feature: Task management
  As an agent or a person who keeps a task board
  I want one tool to store, change, and query tasks safely
  So that work is tracked in one file and every change is checked

  @R-TASK-001
  Scenario Outline: Each file, task, and subtask command does its work and exits 0
    Given <setup>
    When I run the command <command> with its required arguments
    Then <effect>
    And the exit code is 0

    Examples:
      | command | setup                                  | effect                                                   |
      | init    | no board file                          | the board file exists with an empty todos list           |
      | list    | a board with one task                  | the output lists the task                                |
      | show    | a board with one task                  | the output holds the fields of the task                  |
      | add     | a board with one task                  | the board holds a second task with a new id              |
      | update  | a board with one task                  | the task holds the new value                             |
      | done    | a board with one task                  | the task is done                                         |
      | start   | a board with one pending task          | the task is in_progress                                  |
      | remove  | a board with one task                  | the board holds no task                                  |
      | move    | a board with a task and a second task  | the second task is a subtask of the first                |
      | clean   | a board with one done task             | the done task is removed and the output reports it       |
      | meta    | a board with one task                  | the output holds the meta record                         |
      | refs    | a board with one task that holds a ref | the output lists the ref with its open and done counts   |
      | config  | a board with one task                  | the output holds the effective settings                  |

  @R-TASK-001
  Scenario: A parser rejection is exit 2
    Given a board with one task
    When I run list with an unknown switch
    Then the exit code is 2

  @R-TASK-001
  Scenario: A move without exactly one of parent and root is a usage error
    Given a board with two tasks
    When I run move with neither --parent nor --root
    Then the exit code is 2
    And nothing is written

  @R-TASK-001
  Scenario: A move with both parent and root is a usage error
    Given a board with two tasks
    When I run move with --parent and --root
    Then the exit code is 2
    And nothing is written

  @R-TASK-001
  Scenario: A due date that is not a calendar date is a usage error
    Given a board with one task
    When I run update with --due 2026-02-30
    Then the exit code is 2
    And nothing is written

  @R-TASK-001
  Scenario: An unknown task id is task_not_found with the closest ids as candidates
    Given a board with the tasks T-01 and T-02
    When I show the task T-03
    Then the error code is task_not_found
    And the subject is T-03
    And the candidates hold the closest ids

  @R-TASK-001
  Scenario: A blocked reason with a status other than blocked is a usage error
    Given a board with one task
    When I run update with --status in_progress and --blocked-reason "waiting"
    Then the exit code is 2
    And nothing is written

  @R-TASK-002
  Scenario: The board path comes from the file switch, then the environment, then the current folder
    Given boards named by --file, by TODOS_FILE, and by todos.yaml in the current folder
    When I run list with each source set in turn
    Then the file switch wins over TODOS_FILE
    And TODOS_FILE wins over todos.yaml in the current folder

  @R-TASK-002
  Scenario: A missing board file is file_not_found
    Given no board file
    When I run list
    Then the error code is file_not_found
    And the error names the file

  @R-TASK-002
  Scenario: A writer that cannot take the lock in time fails with lock_timeout
    Given a board whose lock is held by another writer
    When I run add and the lock wait runs out
    Then the error code is lock_timeout with exit 12
    And nothing is written

  @R-TASK-002
  Scenario: A reader does not wait for the lock
    Given a board whose lock is held by another writer
    When I run list
    Then the list is printed at once
    And the exit code is 0

  @R-TASK-002
  Scenario: A write is confirmed in the output
    Given a board with one task
    When I update the title of the task
    Then the output lists the change with the old and new values
    And the board file holds the new title

  @R-TASK-002
  Scenario: A write failure is write_failed and exit 1
    Given a board in a folder that cannot be written
    When I add a task
    Then the error code is write_failed with exit 1

  @R-TASK-003
  Scenario: Init creates an empty board
    Given no board file
    When I run init
    Then the board file exists
    And the board holds an empty todos list
    And the meta created and updated times are equal

  @R-TASK-003
  Scenario: Init does not overwrite an existing board
    Given a board with one task
    When I run init for the same path
    Then the error code is already_exists
    And the board still holds the task

  @R-TASK-003
  Scenario: Init stores an optional title
    Given no board file
    When I run init with --title "Release work"
    Then the meta title is "Release work"

  @R-TASK-003
  Scenario: A command other than init on a missing board names the missing file
    Given no board file
    When I run add with a title
    Then the error code is file_not_found
    And no file is created

  @R-TASK-004
  Scenario Outline: A malformed structure is refused on load
    Given a board file with <fault>
    When I run list
    Then the error code is invalid_file
    And the error names the file

    Examples:
      | fault                                |
      | a top level that is not a mapping    |
      | no todos key                         |
      | a todos value that is not a list     |
      | a subtasks value that is not a list  |
      | an entry that is not a mapping       |
      | the same id twice at different depths |

  @R-TASK-004
  Scenario: A dependency on an unknown task is dropped on load with a note
    Given a board whose task T-01 depends on T-99 that does not exist
    When I run show for T-01
    Then the output holds a dropped note naming T-01 and T-99

  @R-TASK-004
  Scenario: A task with no status reads as pending and one with no priority reads as 5
    Given a board whose task has no status and no priority
    When I run show for the task
    Then the task is shown as pending with a note
    And the task is listed with priority 5

  @R-TASK-004
  Scenario: A repaired board is not written by a read command
    Given a board whose task has no status
    When I run list
    Then the board file is unchanged

  @R-TASK-004
  Scenario: A task that depends on itself is refused
    Given a board with one task T-01
    When I run update for T-01 with --add-depends-on T-01
    Then the error mentions that task T-01 cannot depend on itself
    And nothing is written

  @R-TASK-004
  Scenario: A dependency on a missing task is refused on write
    Given a board with one task T-01
    When I run update for T-01 with --add-depends-on T-77
    Then the error mentions that dependency T-77 was not found
    And nothing is written

  @R-TASK-004
  Scenario: A dependency loop is refused before anything is written
    Given a board where T-02 depends on T-01
    When I run update for T-01 with --add-depends-on T-02
    Then the error holds a dependency loop path
    And nothing is written

  @R-TASK-004
  Scenario: A write that fails validation says nothing was written
    Given a board file hand-edited so a task holds a priority of 12
    When I run update with a new title for that task
    Then the error code is validation_failed
    And the error says nothing was written
    And the board file is unchanged

  @R-TASK-004
  Scenario: Comments and layout survive a write
    Given a board file with a comment line and a blank line between tasks
    When I update the title of one task
    Then the comment line is still in the file
    And the blank line is still in the file

  @R-TASK-004
  Scenario: A write keys the task in the schema's order
    Given a board with one task
    When I update the task so that several fields are set
    Then the keys of the task appear in the order the schema gives

  @R-TASK-005
  Scenario: A generated task id is T- and a counter in lowercase hex
    Given an empty board
    When I add a task titled "First"
    Then the new task id is T-01

  @R-TASK-005
  Scenario: Add with an id imports an existing id
    Given an empty board
    When I add a task with --id ext-17
    Then the new task id is ext-17
    And the counter meta.last_id is unchanged

  @R-TASK-005
  Scenario: Add with an id that exists is task_exists
    Given a board with the task T-01
    When I add a task with --id T-01
    Then the error code is task_exists
    And nothing is written

  @R-TASK-005
  Scenario: Add with an id in T- form above the counter raises the counter
    Given an empty board
    When I add a task with --id T-0a
    Then the counter meta.last_id is 0a in the same write

  @R-TASK-005
  Scenario: A task can be renamed to a free id and dependencies follow
    Given a board where T-02 depends on T-01
    When I run update for T-01 with --new-id T-10
    Then the task has the id T-10
    And T-02 depends on T-10

  @R-TASK-005
  Scenario: A rename to an existing id is refused
    Given a board with the tasks T-01 and T-02
    When I run update for T-01 with --new-id T-02
    Then the tool refuses the rename
    And nothing is written

  @R-TASK-005
  Scenario: A rename to an empty id is refused
    Given a board with the task T-01
    When I run update for T-01 with an empty --new-id
    Then the error says --new-id must not be empty
    And nothing is written

  @R-TASK-005
  Scenario: An add retried with the same title is not repeated
    Given a board with an open task titled "Write notes"
    When I add a task titled "Write notes" at the same level
    Then the output holds the id of the first task and created false
    And the output holds a dropped note
    And the board holds one task

  @R-TASK-006
  Scenario: A subtask is added under an existing parent
    Given a board with the task T-01
    When I add a task with --parent T-01
    Then the new task sits in the subtasks of T-01

  @R-TASK-006
  Scenario: A subtask under a missing parent is parent_not_found
    Given a board with the task T-01
    When I add a task with --parent T-77
    Then the error code is parent_not_found
    And nothing is written

  @R-TASK-006
  Scenario: A move under another task puts the task at the end of that parent's subtasks
    Given a board with the tasks T-01 and T-02
    When I move T-02 with --parent T-01
    Then T-02 is the last subtask of T-01
    And the output holds parent T-01

  @R-TASK-006
  Scenario: A move into the task's own subtree is refused
    Given a board where T-02 is a subtask of T-01
    When I move T-01 with --parent T-02
    Then the error code is move_into_subtree with exit 1
    And nothing is written

  @R-TASK-006
  Scenario: A move to the top level of a top-level task is unchanged
    Given a board with the top-level task T-01
    When I move T-01 with --root
    Then the output says unchanged
    And the exit code is 0

  @R-TASK-006
  Scenario: A move to the parent the task already has is unchanged
    Given a board where T-02 is a subtask of T-01
    When I move T-02 with --parent T-01
    Then the output says unchanged
    And the exit code is 0

  @R-TASK-006
  Scenario: A move empties the old parent's subtasks list and removes the empty list
    Given a board where T-02 is the only subtask of T-01
    When I move T-02 with --root
    Then T-01 holds no subtasks key

  @R-TASK-006
  Scenario: Removing a task with subtasks needs recursion
    Given a board where T-02 is a subtask of T-01
    When I remove T-01 without --recursive
    Then the error code is has_subtasks
    And the remedy is the same command with --recursive
    And nothing is written

  @R-TASK-006
  Scenario: A recursive remove drops the removed ids from every dependency
    Given a board where T-03 depends on T-02 and T-02 is a subtask of T-01
    When I remove T-01 with --recursive
    Then T-03 holds no depends_on key
    And the output holds removed_subtasks 1

  @R-TASK-006
  Scenario: Clean removes done tasks and reports each one
    Given a board with one done task and one pending task
    When I run clean
    Then the done task is removed
    And the output lists the removed id and title
    And the output holds a remaining count of 1

  @R-TASK-006
  Scenario: Clean keeps a done parent that still has an open subtask
    Given a board with a done task that has a pending subtask
    When I run clean
    Then the done parent is kept with only the pending subtask

  @R-TASK-006
  Scenario: Clean with nothing to remove writes nothing
    Given a board with only open tasks
    When I run clean
    Then the output says unchanged
    And the exit code is 0
    And the board file is unchanged

  @R-TASK-006
  Scenario: Clean reports the dependencies it pruned
    Given a board where a pending task depends on a done task
    When I run clean
    Then the output lists the pruned dependency with the task and the removed id

  @R-TASK-007
  Scenario: A text field is set when non-empty and cleared when empty
    Given a board with one task
    When I set the description to "Notes" and then to an empty value
    Then the description is first "Notes"
    And the description is then deleted

  @R-TASK-007
  Scenario: The title has no clear
    Given a board with one task
    When I run update with an empty --title
    Then the tool refuses the change
    And the title is unchanged

  @R-TASK-007
  Scenario: A due date is checked as a date
    Given a board with one task
    When I run update with --due 2026-12-31
    Then the due date is 2026-12-31

  @R-TASK-007
  Scenario: An empty due value clears the due date
    Given a board with a task that has a due date
    When I run update with an empty --due
    Then the due date is deleted

  @R-TASK-007
  Scenario: Assignee can be a human, an agent, or a lane
    Given a board in a fleet with one lane
    When I assign tasks to a human, to an agent, and to the lane
    Then each assignee holds its name, fleet, and type

  @R-TASK-007
  Scenario: An agent assignee needs an agent type
    Given a board in a fleet
    When I run update with --assignee-type agent and a name but no --agent-type
    Then the tool refuses the change
    And nothing is written

  @R-TASK-007
  Scenario: Clear-assignee removes the assignee
    Given a board with a task assigned to a human
    When I run update with --clear-assignee
    Then the task has no assignee

  @R-TASK-007
  Scenario: An update that changes nothing is unchanged with exit 0
    Given a board with a task titled "Same"
    When I run update with --title "Same"
    Then the output says unchanged
    And the exit code is 0

  @R-TASK-007
  Scenario: An invalid value discards every change in the call
    Given a board with one task
    When I run update with a valid new title and an invalid priority
    Then the error code is invalid_value with exit 1
    And the title is unchanged

  @R-TASK-008
  Scenario: Tags are added without duplicates
    Given a board with a task tagged "ops"
    When I run update with --add-tags ops and --add-tags infra
    Then the task holds the tags ops and infra once each

  @R-TASK-008
  Scenario: A list field that is emptied is deleted
    Given a board with a task that has one repo
    When I run update with --remove-repos for that repo
    Then the task holds no repos key

  @R-TASK-008
  Scenario: A list edit with no effect is reported as unchanged
    Given a board with a task tagged "ops"
    When I run update with --add-tags ops
    Then the output says unchanged

  @R-TASK-008
  Scenario: Clear, remove, and add apply in that order
    Given a board with a task tagged "a" and "b"
    When I run update with --clear-tags and --add-tags c
    Then the task holds only the tag c

  @R-TASK-008
  Scenario: A repos entry that is empty is refused
    Given a board with one task
    When I add a repo that is an empty string
    Then the tool refuses the change
    And nothing is written

  @R-TASK-008
  Scenario: Lands-together is set, and cleared by deleting the key
    Given a board with one task
    When I run update with --lands-together and then with --no-lands-together
    Then the task holds lands_together true after the first call
    And the task holds no lands_together key after the second call

  @R-TASK-009
  Scenario Outline: A status change that the table allows is applied
    Given a board with a task in status <from>
    When I update the task to status <to> with the values that status needs
    Then the task has status <to>
    And the status history ends with <to>

    Examples:
      | from        | to          |
      | pending     | in_progress |
      | pending     | blocked     |
      | pending     | done        |
      | in_progress | in_review   |
      | in_progress | done        |
      | in_progress | pending     |
      | blocked     | pending     |
      | in_review   | done        |
      | in_review   | in_progress |

  @R-TASK-009
  Scenario: A change the table does not allow is refused
    Given a board with a task in status blocked
    When I update the task to status done
    Then the error code is transition_not_allowed
    And nothing is written

  @R-TASK-009
  Scenario: A final status returns to pending only on reopen
    Given a board with a done task
    When I update the task to pending without --reopen
    Then the error code is transition_not_allowed
    And the task is still done

  @R-TASK-009
  Scenario: A reopen clears the reason fields and marks the history entry
    Given a board with a cancelled task that has a reason
    When I update the task to pending with --reopen
    Then the task has no reason
    And the last history entry has reopen true

  @R-TASK-009
  Scenario: Status is matched ignoring case
    Given a board with one pending task
    When I update the task to status IN_PROGRESS
    Then the task has status in_progress

  @R-TASK-009
  Scenario: Every status change appends a history entry and never edits an old one
    Given a board with one task
    When I start the task and then complete it
    Then the status history holds three entries in order
    And each entry holds the status, the time, and the actor

  @R-TASK-009
  Scenario: Done appends the entry that holds the completion time
    Given a board with an in-progress task
    When I run done for the task
    Then the last history entry has status done
    And the output lists that entry in the changes

  @R-TASK-009
  Scenario: Start sets the task in progress in one call
    Given a board with a pending task
    When I run start for the task
    Then the task has status in_progress

  @R-TASK-009
  Scenario: Cancelled and superseded need their fields
    Given a board with two pending tasks
    When I cancel one without a reason and supersede the other without replaced_by
    Then both changes are refused
    And nothing is written

  @R-TASK-009
  Scenario: Superseded names an existing replacement
    Given a board with the tasks T-01 and T-02
    When I supersede T-01 with replaced_by T-02
    Then T-01 has status superseded and replaced_by T-02

  @R-TASK-009
  Scenario: A history that does not end on the status is a field conflict
    Given a board whose task has status done but a history that ends on pending
    When I run update on that task
    Then the error code is field_conflict with exit 10
    And the remedy says to hand-edit the status or add the missing entry

  @R-TASK-009
  Scenario: Derived field changes are reported as normalized notes
    Given a board with a blocked task
    When I update the task to in_progress
    Then the blocked reason is cleared
    And the output holds a normalized note with step derived for blocked_reason

  @R-TASK-010
  Scenario: A blocked reason alone sets the status to blocked
    Given a board with a pending task
    When I run update with --blocked-reason "waiting on review"
    Then the task has status blocked
    And the blocked reason is "waiting on review"

  @R-TASK-010
  Scenario: Blocked needs a reason
    Given a board with a pending task
    When I update the task to blocked without a reason
    Then the change is refused
    And nothing is written

  @R-TASK-010
  Scenario: Leaving blocked removes the reason without an earlier call
    Given a board with a blocked task
    When I run update with --status in_progress
    Then the task has no blocked reason

  @R-TASK-010
  Scenario: A blocked reason on a task that is not blocked is a validation error
    Given a board file where a pending task holds a blocked reason
    When I run update on the task with --priority 3
    Then the error code is validation_failed

  @R-TASK-011
  Scenario: Add with a past time sets the creation time
    Given an empty board
    When I add a task with --at 2026-01-05T09:00:00-05:00
    Then the first history entry has that time
    And the task creation time shown is that time

  @R-TASK-011
  Scenario: Update with a past time adds a history entry with that time
    Given a board with a task created at 2026-01-05T09:00:00-05:00
    When I run update with --status in_progress and --at 2026-01-06T09:00:00-05:00
    Then the last history entry has that time

  @R-TASK-011
  Scenario: A time before the last history entry is an error
    Given a board with a task whose last history time is 2026-01-06T09:00:00-05:00
    When I run update with --status in_progress and --at 2026-01-05T09:00:00-05:00
    Then the tool refuses the time
    And nothing is written

  @R-TASK-011
  Scenario: A time for the status the task already has is an error
    Given a board with a pending task
    When I run update with --status pending and --at a later time
    Then the tool refuses the change
    And nothing is written

  @R-TASK-011
  Scenario: Update with a time and no status or blocked reason is a usage error
    Given a board with one task
    When I run update with --at and only a new title
    Then the exit code is 2

  @R-TASK-011
  Scenario: A status change without a time uses the current time
    Given a board with a pending task
    When I run start for the task
    Then the last history entry has the current time

  @R-TASK-012
  Scenario: A fleet start claims the task for the caller
    Given a fleet board with a pending task assigned to an agent
    When that agent runs start for the task
    Then the task is in_progress
    And the last history entry names that agent as actor

  @R-TASK-012
  Scenario: The claim ends when the task leaves in_progress
    Given a fleet board with a task claimed by an agent
    When the claimant updates the task to in_review
    Then the task is in_review
    And its last history entry is in_review

  @R-TASK-012
  Scenario: Another peer cannot start a task that a peer has claimed
    Given a fleet board with a lane task claimed by one peer
    When another peer of the lane runs start for the task
    Then the tool refuses and names the claimant
    And nothing is written

  @R-TASK-012
  Scenario: The same claimant starting again changes nothing
    Given a fleet board with a task claimed by an agent
    When the same agent runs start for the task again
    Then the claim keeps its original time
    And the history gains no entry

  @R-TASK-012
  Scenario: A peer of the lane can claim a lane task
    Given a fleet board with a pending task assigned to a lane
    When a peer of the lane runs start for the task
    Then the task is claimed by that peer

  @R-TASK-012
  Scenario: A caller who is neither the named agent nor a peer cannot start the task
    Given a fleet board with a pending task assigned to one agent
    When a different agent runs start for the task
    Then the tool refuses the start
    And nothing is written

  @R-TASK-012
  Scenario: Only the claimant or its captain can release a claim
    Given a fleet board with a task claimed by a worker whose captain is another agent
    When a third agent updates the task to pending
    Then the tool refuses and names who may release the claim
    And nothing is written

  @R-TASK-012
  Scenario: The captain releases a claim by setting the task pending
    Given a fleet board with a task claimed by a worker whose captain is another agent
    When the captain updates the task to pending
    Then the task is pending
    And the task holds no claim

  @R-TASK-012
  Scenario: A claimant with no captain releases its own claim
    Given a fleet board with a task claimed by the top captain
    When the top captain updates the task to pending
    Then the task is pending

  @R-TASK-012
  Scenario: A start outside a fleet makes no claim check
    Given a board outside a fleet with a pending task
    When I run start for the task
    Then the task is in_progress
    And the output holds a claim_skipped_no_fleet note

  @R-TASK-012
  Scenario: A dry run start performs the checks and writes nothing
    Given a fleet board with a task claimed by one peer
    When another peer runs start with --dry-run
    Then the tool refuses and names the claimant
    And the board file is unchanged

  @R-TASK-013
  Scenario Outline: A ref is accepted in each input form
    Given a board with a task and a tracker named github
    When I run update with --add-ref <input>
    Then the task holds a ref with the type, the id, and the tracker where given

    Examples:
      | input                                   |
      | issue:42                                |
      | issue@github:42                         |
      | {"type": "issue", "id": "42", "url": "https://example.org/42"} |

  @R-TASK-013
  Scenario: A ref with a key other than type, tracker, id, and url is refused
    Given a board with one task
    When I add a ref mapping with an extra key
    Then the tool refuses the ref
    And nothing is written

  @R-TASK-013
  Scenario: A ref in no accepted form is a usage error
    Given a board with one task
    When I add the ref text "no-colon"
    Then the exit code is 2

  @R-TASK-013
  Scenario: An unknown ref type lists the known types and the remedies
    Given a board with one task
    When I add a ref of the type nosuchtype
    Then the error code is unknown_ref_type
    And the candidates hold the known types
    And the remedies name the config command and the type other

  @R-TASK-013
  Scenario: A ref type is resolved only by a deterministic step or the close-match rule
    Given a board with one task
    When I add a ref with a type that only distantly resembles a known type
    Then the type is not applied
    And the known type appears only as a candidate

  @R-TASK-013
  Scenario: Equal refs are skipped on add
    Given a board with a task that holds one ref
    When I add the same ref again
    Then the task holds the ref once

  @R-TASK-013
  Scenario: Removing a ref that matches nothing is an error
    Given a board with a task that holds no refs
    When I run update with --remove-ref issue:9
    Then the error names the ref and the task

  @R-TASK-013
  Scenario: Clear, remove, and add apply in that order and an emptied refs list is deleted
    Given a board with a task that holds one ref
    When I run update with --clear-refs and --add-ref issue:2
    Then the task holds only the ref issue:2

  @R-TASK-013
  Scenario: A ref's link is computed and never stored
    Given a board with a github tracker and a task with the ref issue@github:org/repo#5
    When I show the task
    Then the shown ref holds a link built from the tracker template
    And the board file holds no link for that ref

  @R-TASK-014
  Scenario: A ref without a tracker infers the one candidate and says so
    Given a board with one tracker of type github and a task
    When I add the ref issue:org/repo#5
    Then the stored ref holds that tracker
    And the output holds a defaulted note

  @R-TASK-014
  Scenario: A ref with two candidate trackers is an error that names them
    Given a board with two trackers of type github
    When I add the ref issue:org/repo#5
    Then the error names both trackers
    And the error shows the form TYPE@TRACKER:ID

  @R-TASK-014
  Scenario: A subtask inherits its ancestors' refs without writing them
    Given a board where a parent holds the ref issue:7 and a subtask holds none
    When I run list with --ref issue:7
    Then the subtask is listed
    And the board file holds no ref on the subtask

  @R-TASK-014
  Scenario: Show prints inherited refs with the ancestor that gave them
    Given a board where a parent holds the ref issue:7
    When I show the parent's subtask
    Then the shown refs hold issue:7 with from naming the parent

  @R-TASK-014
  Scenario: Config prints the effective settings
    Given a board with a tracker and a user settings file with a ref type
    When I run config with no change switch
    Then the output holds ref_types as board, user, and built_in
    And the output holds the trackers and a summary

  @R-TASK-014
  Scenario: Config adds a ref type and a tracker to the board
    Given a board with one task
    When I run config with --ref-type design and then --tracker corp --type jira
    Then the board config holds the ref type design
    And the board config holds the tracker corp of type jira

  @R-TASK-014
  Scenario: Config with --user writes the user settings file
    Given a board and no user settings file
    When I run config with --user and --ref-type design
    Then the user settings file holds the ref type design
    And the board config is unchanged

  @R-TASK-014
  Scenario: A tracker or type switch without its partner is a usage error
    Given a board with one task
    When I run config with --tracker corp and no --type
    Then the exit code is 2

  @R-TASK-014
  Scenario: A built-in ref type cannot be removed
    Given a board with one task
    When I run config with --remove-ref-type for a built-in type
    Then the tool refuses the change
    And nothing is written

  @R-TASK-014
  Scenario: A name that does not fit the ref name form is refused
    Given a board with one task
    When I run config with --ref-type "Bad Name!"
    Then the error says the name is invalid

  @R-TASK-014
  Scenario: Adding a ref type the board already holds is unchanged
    Given a board whose config holds the ref type design
    When I run config with --ref-type design
    Then the output says unchanged

  @R-TASK-014
  Scenario: An invalid user settings file is ignored with a note on a read
    Given a board and a user settings file that fails its schema
    When I run list with --ref issue
    Then the output holds a source_ignored note

  @R-TASK-014
  Scenario: The board's tracker wins over the user's tracker of the same name
    Given a board tracker corp with one URL and a user tracker corp with another
    When I show a task whose ref uses the tracker corp
    Then the link uses the board tracker's template

  @R-TASK-014
  Scenario: Refs with a spec reports the matching tasks and counts
    Given a board with two tasks that hold the ref issue:7 and one of them done
    When I run refs issue:7
    Then the output holds tasks 2, done 1, and open 1
    And the output lists each matching task with its id, status, and title

  @R-TASK-014
  Scenario: Refs with no match reports zeros and an empty list
    Given a board with one task
    When I run refs issue:99
    Then the output holds tasks 0 and an empty items list

  @R-TASK-014
  Scenario: Refs with no spec lists each distinct ref once
    Given a board with two tasks that hold the same ref
    When I run refs with no spec
    Then the output lists that ref once with its open and done counts

  @R-TASK-015
  Scenario: List shows open tasks by default
    Given a board with one pending, one in-progress, one blocked, one in-review, and one done task
    When I run list
    Then the output holds the four open tasks
    And the done task is not listed

  @R-TASK-015
  Scenario: List with a status filter shows tasks of that status
    Given a board with one pending task and one done task
    When I run list with --status done
    Then only the done task is listed

  @R-TASK-015
  Scenario: List filters by tag, repository, and priority
    Given a board with tasks that differ in tags, repos, and priority
    When I run list with --tag ops, then --repo core, then --priority 2
    Then each call lists only the tasks that match its filter

  @R-TASK-015
  Scenario: List orders by priority, then creation time, then id
    Given a board with tasks of different priorities and creation times
    When I run list
    Then the tasks come out by priority from 0 to 9
    And tasks of equal priority come out oldest first
    And tasks of equal priority and time come out by id

  @R-TASK-015
  Scenario: A task with no priority counts as 5 in the order
    Given a board with a task of priority 4, a task with no priority, and a task of priority 6
    When I run list
    Then the task with no priority sits between the other two

  @R-TASK-015
  Scenario: The ready filter lists pending tasks whose dependencies are all done
    Given a board with a pending task that depends on a done task and one that depends on a pending task
    When I run list with --ready
    Then only the task whose dependencies are done is listed

  @R-TASK-015
  Scenario: A cancelled dependency leaves a task not ready
    Given a board with a pending task that depends on a cancelled task
    When I run list with --ready
    Then the task is not listed

  @R-TASK-015
  Scenario: List search uses the shared matcher over title, description, and ref ids
    Given a board with one task whose description holds "rollout" and one that does not
    When I run list with --search rollout
    Then only the task with the description is listed
    And the heading shows the search pattern

  @R-TASK-015
  Scenario: List with several refs needs all to match unless any is given
    Given a board with a task that holds issue:1 and a task that holds issue:2
    When I run list with --ref issue:1 --ref issue:2, then again with --any
    Then the first call lists no task
    And the second call lists both tasks

  @R-TASK-015
  Scenario: A ref spec with a trailing star matches by prefix
    Given a board with tasks that hold issue:100 and issue:200
    When I run list with --ref "issue:1*"
    Then only the task with issue:100 is listed

  @R-TASK-015
  Scenario: A list that matches nothing prints a message naming the filters
    Given a board with one task
    When I run list with --tag nosuchtag
    Then the output has no tasks
    And a message names the filter given
    And the exit code is 0

  @R-TASK-015
  Scenario: A matching subtask is listed flat
    Given a board with a pending subtask under a pending parent
    When I run list
    Then the subtask appears in the same flat list as its parent

  @R-TASK-015
  Scenario: Show prints the task and nests subtasks one level deeper
    Given a board with a task that has a subtask
    When I show the task
    Then the first line holds the task path
    And the subtask is printed after a blank line one level deeper

  @R-TASK-015
  Scenario: Show prints each set field
    Given a board with a task that has a description, tags, and a due date
    When I show the task
    Then the output holds the description, the tags, and the due date
    And fields that are not set are not printed

  @R-TASK-016
  Scenario Outline: A dry run reports the change and writes nothing
    Given a board with the tasks T-01 and T-02
    When I run <command> with --dry-run
    Then the output holds <note>
    And the board file is unchanged

    Examples:
      | command                  | note         |
      | add with a title         | would_create |
      | update with a new title  | would_update |
      | remove of T-02           | would_remove |

  @R-TASK-016
  Scenario: A dry run fails as the real command would
    Given a board with one task
    When I run update with an invalid priority and --dry-run
    Then the error code is invalid_value
    And the board file is unchanged

  @R-TASK-016
  Scenario: A dry run of clean reports the same record with dry_run true
    Given a board with a done task
    When I run clean with --dry-run
    Then the output holds dry_run true and the task that would be removed
    And the board file is unchanged

  @R-TASK-016
  Scenario: A dry run of a retried add prints the match
    Given a board with an open task titled "Write notes"
    When I add a task titled "Write notes" with --dry-run
    Then the output holds created false

  @R-TASK-016
  Scenario: Add prints the id and created
    Given an empty board
    When I add a task titled "First"
    Then the output holds the id and created true

  @R-TASK-016
  Scenario: Move and remove report the parent and the removed subtasks
    Given a board with a parent that has one subtask and a second task
    When I move the second task under the parent and remove the parent with --recursive
    Then the move output holds parent
    And the remove output holds removed_subtasks

  @R-TASK-005 @R-TASK-006 @R-TASK-022
  Scenario: A write sets the updated time and creates meta when missing
    Given a board file with no meta section
    When I add a task
    Then the board holds a meta section with an updated time

  @R-TASK-016
  Scenario: Output is one YAML document
    Given a board with one task
    When I run list
    Then the output is one YAML document

  @R-TASK-017
  Scenario: Append description joins the new text after a blank line
    Given a board with a task whose description is "First part"
    When I run update with --append-description "Second part"
    Then the description is "First part", a blank line, then "Second part"

  @R-TASK-017
  Scenario: Prepend description joins the new text before a blank line
    Given a board with a task whose description is "First part"
    When I run update with --prepend-description "Zero part"
    Then the description is "Zero part", a blank line, then "First part"

  @R-TASK-017
  Scenario: Append sets the description when the task has none
    Given a board with a task that has no description
    When I run update with --append-description "Only part"
    Then the description is "Only part"

  @R-TASK-017
  Scenario: Appending together with a full description is a usage error
    Given a board with one task
    When I run update with --description and --append-description
    Then the exit code is 2
    And nothing is written

  @R-TASK-017
  Scenario: The older spelling of the append switch is accepted
    Given a board with a task whose description is "First part"
    When I run update with --description-append "Second part"
    Then the description holds both parts

  @R-TASK-018
  Scenario: A reason with the target status blocked sets the blocked reason
    Given a board with a pending task
    When I run update with --status blocked and --reason "waiting"
    Then the task is blocked with the blocked reason "waiting"

  @R-TASK-018
  Scenario: A reason with the target status cancelled sets the reason field
    Given a board with a pending task
    When I run update with --status cancelled and --reason "no longer needed"
    Then the task is cancelled with the reason "no longer needed"

  @R-TASK-018
  Scenario: A reason with any other target status is refused
    Given a board with a pending task
    When I run update with --status in_progress and --reason "x"
    Then the tool refuses the call
    And nothing is written

  @R-TASK-019
  Scenario: List with the type unassigned lists the tasks that have no assignee
    Given a board with one assigned task and one task with no assignee
    When I run list unassigned
    Then only the task with no assignee is listed

  @R-TASK-020
  Scenario Outline: A priority from 0 to 9 is accepted
    Given a board with one task
    When I run update with --priority <value>
    Then the task has priority <value>

    Examples:
      | value |
      | 0     |
      | 5     |
      | 9     |

  @R-TASK-020
  Scenario Outline: A priority outside 0 to 9 is refused
    Given a board with one task
    When I run update with --priority <value>
    Then the error code is invalid_value
    And the priority is unchanged

    Examples:
      | value |
      | 10    |
      | -1    |
      | high  |

  @R-TASK-020
  Scenario: A lower number lists first and 0 lists before every other priority
    Given a board with tasks of priority 0, 1, and 9
    When I run list
    Then the tasks come out as 0, 1, and 9

  @R-TASK-020
  Scenario: A priority filter takes an integer from 0 to 9
    Given a board with tasks of priority 0 and 3
    When I run list with --priority 0
    Then only the task of priority 0 is listed

  @R-TASK-021
  Scenario: A task can be assigned to a lane of the fleet
    Given a fleet board and a lane of the fleet
    When I assign a task to the lane
    Then the assignee has type lane and the lane's name
    And the assignee has no harness and no requires_human_review

  @R-TASK-021
  Scenario: A lane name that is not a lane of the fleet is refused with the lanes listed
    Given a fleet board with the lane workers
    When I assign a task to the lane nosuchlane
    Then the error lists the lanes of the fleet
    And nothing is written

  @R-TASK-021
  Scenario: The first peer to start a lane task claims it and the second peer cannot
    Given a fleet board with a lane task and two peers
    When the first peer starts the task
    Then the task is claimed by the first peer
    And the second peer cannot start it

  @R-TASK-022
  Scenario: Task and subtask ids come from one counter
    Given an empty board
    When I add a task and then a subtask of it and then a second task
    Then the ids are T-01, T-02, and T-03

  @R-TASK-022
  Scenario: The counter widens by a pair of digits after ff
    Given a board whose counter meta.last_id is ff
    When I add a task
    Then the new task id is T-0100

  @R-TASK-022
  Scenario: An id is never reused after a remove
    Given a board with the tasks T-01 and T-02
    When I remove T-02 and add a task
    Then the new task id is T-03

  @R-TASK-022
  Scenario: The counter is stored as quoted digits
    Given an empty board
    When I add a task
    Then the board file holds meta.last_id as a quoted string

  @R-TASK-022
  Scenario: A counter below the highest id is raised on load
    Given a board file with the task T-0a and meta.last_id 03
    When I add a task
    Then the new task id is T-0b

  @R-TASK-022
  Scenario: An id does not change when the task moves
    Given a board with the tasks T-01 and T-02
    When I move T-02 under T-01
    Then the task is still named T-02

  @R-TASK-022
  Scenario: List and show print the path of a nested task
    Given a board where T-02 is a subtask of T-01
    When I list the tasks and show T-02
    Then the listing holds the path T-01/T-02
    And the show output's first line holds the path T-01/T-02

  @R-TASK-022
  Scenario: A top-level task's path is its id alone
    Given a board with the task T-01
    When I list the tasks
    Then the path of T-01 is T-01

  @R-TASK-022
  Scenario: The path is never stored
    Given a board where T-02 is a subtask of T-01
    When I list the tasks
    Then the board file holds no path field

  @R-TASK-022
  Scenario: No id is made from the title
    Given an empty board
    When I add a task titled "Deploy the thing"
    Then the id does not contain any word of the title

  @R-TASK-023
  Scenario: A task can record the user's words with where and when
    Given a board in a pane of the fleet
    When I add a task with --directed-by "Please fix the build" and --directed-where pane:p-1 and --directed-when a past time
    Then the task holds directed_by with the text, the where, and the when

  @R-TASK-023
  Scenario: Where defaults to the current pane
    Given a board and a pane identified in the environment
    When I add a task with --directed-by "Please fix the build"
    Then directed_by holds a where of type pane with that pane id

  @R-TASK-023
  Scenario: A missing pane with no where is a usage error
    Given a board and no pane in the environment
    When I add a task with --directed-by "Please fix the build" and no --directed-where
    Then the exit code is 2
    And nothing is written

  @R-TASK-023
  Scenario: When defaults to now with a note
    Given a board and a pane identified in the environment
    When I add a task with --directed-by "Please fix the build" and no --directed-when
    Then directed_by holds the current time
    And the output holds a defaulted note

  @R-TASK-023
  Scenario: A time more than 5 minutes ahead is refused
    Given a board and a pane identified in the environment
    When I add a task with --directed-by and --directed-when 10 minutes ahead
    Then the tool refuses the time
    And nothing is written

  @R-TASK-023
  Scenario: Where or when without the quoted words is a usage error
    Given a board with one task
    When I run update with --directed-where pane:p-1 and no --directed-by
    Then the exit code is 2

  @R-TASK-023
  Scenario: A where type outside the closed list is refused
    Given a board with one task
    When I run update with --directed-by "text" and --directed-where smoke:signal
    Then the tool refuses the where type
    And nothing is written

  @R-TASK-023
  Scenario: Clear-directed-by deletes the record
    Given a board with a task that holds directed_by
    When I run update with --clear-directed-by
    Then the task holds no directed_by

  @R-TASK-023
  Scenario: The tool never derives the quote
    Given a board with one task
    When I add a task with no directed switches
    Then the task holds no directed_by

  @R-TASK-024
  Scenario: An id given with add is cut after its fifth word and the cut is reported
    Given an empty board
    When I add a task with --id one-two-three-four-five-six-seven
    Then the new task id is one-two-three-four-five
    And the result holds a normalized note from "one-two-three-four-five-six-seven" to "one-two-three-four-five"

  @R-TASK-024
  Scenario: An id of five words or fewer is kept as given with no note
    Given an empty board
    When I add a task with --id one_two.three
    Then the new task id is one_two.three
    And the result holds no note

  @R-TASK-024
  Scenario: An id given with update --new-id is cut after its fifth word
    Given a board with the task T-01
    When I run update T-01 with --new-id one-two-three-four-five-six-seven
    Then the task id is one-two-three-four-five
    And the result holds a normalized note

  @R-TASK-024
  Scenario: The cut is not an error
    Given an empty board
    When I add a task with --id one-two-three-four-five-six-seven
    Then the command succeeds
    And nothing is refused
