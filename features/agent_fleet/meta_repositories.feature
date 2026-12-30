Feature: Meta repositories
  A meta repository is one fleet whose children are submodules; one tool provides the meta commands.

  @R-META-001
  Scenario: A meta block with a relative path turns meta on
    Given a fleet configuration with a meta block whose path is relative
    When the configuration is read
    Then the fleet has a meta repository at that path

  @R-META-001
  Scenario Outline: An invalid meta block is a configuration error naming the key
    Given a meta block with <fault>
    When the configuration is read
    Then the error names "<key>"

    Examples:
      | fault                       | key             |
      | an absolute path            | path            |
      | a layout outside the two    | worktree_layout |
      | an unknown key "extra"      | extra           |

  @R-META-001
  Scenario: A fleet with no meta key keeps the plain multi-repo rules
    Given a fleet configuration with no meta key
    When the configuration is read
    Then the fleet has no meta repository

  @R-META-002
  Scenario: Every subcommand takes the config option
    Given a meta fleet configuration
    When each of inventory, hygiene, evidence, landing, pin, check, and commit is run with "--config"
    Then none of them fails with a usage error for that option

  @R-META-002
  Scenario: A usage error exits 2
    Given a meta fleet configuration
    When "fleet_meta.py" is run with an unknown subcommand
    Then the exit status is 2

  @R-META-002
  Scenario: A landing with result blocked exits 1
    Given a unit whose first child landed and whose second child is red
    When "landing" is run for the unit
    Then the exit status is 1

  @R-META-003
  Scenario: The inventory lists each submodule with its branch
    Given a meta checkout whose gitmodules lists "app" with branch "dev" and "lib" with no branch
    When "inventory" is run
    Then the items show "app" with target branch "dev"
    And the items show "lib" with target branch "main"

  @R-META-003
  Scenario: Two children ending in the same name are a configuration error
    Given a gitmodules with paths "a/tool" and "b/tool"
    When "inventory" is run
    Then the error names both children

  @R-META-003
  Scenario: A branch starting with a dash is refused before any git call
    Given a child whose gitmodules branch is "-evil"
    When "inventory" is run
    Then the error code is "invalid_branch"
    And the exit status is 1
    And no git command was run for that child

  @R-META-003
  Scenario: An uninitialized child stops the tools that need it
    Given a child that is not initialized
    When "landing" is run
    Then the message points to the "sync" recipe

  @R-META-004
  Scenario: Landing reports a child landed when its commit is reachable from the target tip
    Given a unit with one child whose gate evidence commit is reachable from the target tip
    When "landing" is run for the unit
    Then the child state is "landed"
    And the result is "ready_to_pin"
    And the exit status is 0

  @R-META-004
  Scenario: Landing is read-only
    Given a unit with children in several states
    When "landing" is run for the unit
    Then no file in the meta checkout or the board changes

  @R-META-004
  Scenario: The pin changes only submodule pointers
    Given a unit whose children have landed
    When the captain pins the unit
    Then the pin commit changes only submodule pointers

  @R-META-005
  Scenario: Some child red and none landed holds
    Given a unit with one green child and one red child, none landed
    When "landing" is run for the unit
    Then the result is "hold"
    And the exit status is 10

  @R-META-005
  Scenario: All green and none landed lands the first child
    Given a unit with two green children, none landed
    When "landing" is run for the unit
    Then the result is "land"
    And the next child is the first of them

  @R-META-005
  Scenario: A landed child and a red child is blocked
    Given a unit with one landed child and one red child
    When "landing" is run for the unit
    Then the result is "blocked"
    And the detail names the landed and the failed child

  @R-META-005
  Scenario: Passing evidence from another command is shown as red with a problem
    Given a unit whose evidence for a child uses a command that is not its configured gate
    When "landing" is run for the unit
    Then that child is "red" with a "problem"

  @R-META-006
  Scenario: A pin by a non-captain is refused
    Given a caller whose pane is a live seat that is not the captain or admiral
    When the caller runs "pin"
    Then the error code is "not_pin_owner"
    And the exit status is 10

  @R-META-006
  Scenario: The operator may pin
    Given a caller with no pane id and a unit that is ready
    When the caller runs "pin"
    Then the outcome is "pinned"

  @R-META-006
  Scenario: The pin message names the children and the unit with no trailer
    Given a ready unit with children "app" and "lib" titled "Add login"
    When the captain pins the unit
    Then the commit subject is "pin: app, lib for Add login"
    And the body has one line per child with its short sha and subject
    And the last line is "unit: " followed by the task id
    And the message has no trailer

  @R-META-007
  Scenario: A pin is refused when a SHA is not reachable from the target branch
    Given a unit with a child commit that is not reachable from the target branch
    When the captain runs "pin"
    Then the pin is refused with exit 10

  @R-META-007
  Scenario: A pin is refused when the meta checkout is not on main
    Given a meta checkout on another branch
    When the captain runs "pin"
    Then the pin is refused with exit 10

  @R-META-007
  Scenario: A pin is refused when the index holds another staged path
    Given a meta checkout with an unrelated staged file
    When the captain runs "pin"
    Then the pin is refused and the unrelated file stays staged

  @R-META-007
  Scenario: A dry run reports would_pin and commits nothing
    Given a ready unit
    When the captain runs "pin --dry-run"
    Then the outcome is "would_pin"
    And no commit is made

  @R-META-007
  Scenario: A repos name that is not a child is refused
    Given a unit whose repos names a project that is not a child
    When the captain runs "pin"
    Then the pin is refused naming that name

  @R-META-008
  Scenario: Evidence for a different commit is refused naming both commits
    Given gate evidence for child "app" at one commit
    When the pin is asked to pin a different commit of "app"
    Then the pin is refused naming "app" and both commits

  @R-META-008
  Scenario: A gate run must use the configured gate command and exit 0
    Given gate evidence for child "app" whose command differs from the configured gate
    When the captain runs "pin"
    Then the pin is refused

  @R-META-008
  Scenario: Evidence appends to the task's gate_evidence list
    Given a task on the board
    When "evidence" is run with a child, a commit, a gate command, and exit status 0
    Then the task's gate_evidence list gains one entry for that child

  @R-META-008
  Scenario: A passing request is accepted as evidence
    Given a task on the board
    When "evidence" is run with a child, a commit, and a request address
    Then the task's gate_evidence list gains an entry with "passed" true

  @R-META-008
  Scenario: The pin reads the latest entry per child
    Given a child with a failing entry followed by a passing entry for the same commit
    When the captain runs "pin"
    Then the pin accepts that child

  @R-META-009
  Scenario: Checks run once per root and one failure does not stop another
    Given a meta checkout, one child, and one allowed worktree
    When "check" runs two commands and the first fails
    Then each command runs once in each root
    And the failure of the first is recorded
    And the second still runs

  @R-META-009
  Scenario: The check document ends with a summary and the exit is 1 on error
    Given a check with one failing command
    When "check" runs
    Then "summary" is the last key and holds "errors", "checks", and "error_lines"
    And the exit status is 1

  @R-META-009
  Scenario: Warnings never change the exit status
    Given a check with only a warning
    When "check" runs
    Then the exit status is 0

  @R-META-009
  Scenario: Text output ends with the summary line
    Given a clean check run
    When "check" runs with "--text"
    Then the last line is "Summary: 0 errors in 0 checks; 0 error lines above"

  @R-META-009
  Scenario: A command that exceeds its time limit is recorded as a failure
    Given a command that runs longer than the timeout
    When "check" runs with a short timeout
    Then the command is recorded as timed out

  @R-META-009
  Scenario: A flagged worktree is reported by hygiene and not checked
    Given a worktree inside a child submodule
    When "check" runs a command
    Then the command does not run in that worktree

  @R-META-010
  Scenario: The first layout puts a child's worktree in the meta checkout
    Given layout "child-worktrees-in-meta" and a git-ignored "app_worktrees/"
    When "wt-add app scout-u1 feature" is run
    Then the worktree is at "app_worktrees/scout-u1" in the meta checkout

  @R-META-010
  Scenario: The siblings layout puts the worktree beside the meta checkout
    Given layout "siblings"
    When "wt-add app scout-u1 feature" is run
    Then the worktree is at "../app_wt-scout-u1"

  @R-META-010
  Scenario Outline: A wt-add refusal exits 1 with no worktree created
    Given <state>
    When "wt-add app scout-u1 feature" is run
    Then the exit status is 1
    And no worktree is created

    Examples:
      | state                                              |
      | a path that already exists                         |
      | an uninitialized child                             |
      | a worktree folder that git does not ignore         |

  @R-META-011
  Scenario: A commit on another branch is refused
    Given a meta checkout on a branch other than main with a staged file
    When "commit" is run with a message
    Then the exit status is 1
    And no commit is made

  @R-META-012
  Scenario: A commit with an empty index is refused
    Given a meta checkout on main with nothing staged
    When "commit" is run with a message
    Then the exit status is 1

  @R-META-012
  Scenario: A commit with an unstaged change outside the staged paths is refused
    Given a meta checkout on main with a staged file and a modified unstaged file
    When "commit" is run with a message
    Then the exit status is 1
    And no commit is made

  @R-META-012
  Scenario: A commit waits for the lock and then stops naming it
    Given the meta lock is held by another process
    When "commit" is run and 30 seconds pass
    Then the message names the lock
    And no commit is made

  @R-META-012
  Scenario: A commit on main with a staged file carries the message and no trailer
    Given a meta checkout on main with one staged file
    When "commit" is run with the message "Update notes"
    Then the new commit has the subject "Update notes"
    And the message has no trailer

  @R-META-013
  Scenario Outline: Hygiene flags a worktree the layout does not allow
    Given <state>
    When "hygiene" is run
    Then a finding with code "<code>" is reported
    And the exit status is 1

    Examples:
      | state                                                     | code                   |
      | a worktree inside a child submodule                       | worktree_in_child      |
      | a worktree of the meta repository                         | meta_worktree          |
      | a meta branch other than main                             | meta_branch            |
      | a child worktree outside its worktrees folder             | worktree_misplaced     |
      | a registered worktree whose folder is missing             | worktree_missing       |
      | an unlisted folder in the child worktrees folder          | folder_unlisted        |
      | a folder named like a worktree folder                     | stray_worktree_folder  |
      | a worktrees folder not in gitignore                       | worktrees_not_ignored  |

  @R-META-013
  Scenario: Hygiene reports an unlistable child and goes on with the others
    Given a child whose worktrees git cannot list and a second child with a stray folder
    When "hygiene" is run
    Then a "child_unlistable" finding with status "wrong" names the first child
    And the stray folder of the second child is also reported

  @R-META-013
  Scenario: Hygiene never removes anything
    Given a meta checkout with flagged worktrees
    When "hygiene" is run
    Then every flagged path still exists

  @R-META-013
  Scenario: A clean layout has no findings
    Given a meta checkout whose worktrees are all allowed
    When "hygiene" is run
    Then there are no findings and the exit status is 0

  @R-META-014
  Scenario: Kickoff lists the instruction files in order
    Given a meta root with "meta.md", "AGENTS.md", and "AGENTS.override.md" and an agent-home "AGENTS.md"
    When kickoff runs
    Then "instructions" lists the files found, the meta root files first and the agent home last
    And within the meta root the order is "meta.md", "AGENTS.md", "AGENTS.override.md"

  @R-META-014
  Scenario: A missing instruction file is not listed
    Given a meta root with only "AGENTS.md"
    When kickoff runs
    Then "instructions" lists only the files that exist

  @R-META-014
  Scenario: Kickoff's totals are a summary mapping with no Summary string
    Given a meta fleet
    When kickoff runs
    Then the document has a "summary" mapping
    And the document has no "Summary" string

  @R-META-015
  Scenario Outline: The check reports each missing need with a code
    Given <state>
    When "check" is run
    Then an item with code "<code>" and status "<status>" is reported
    And the exit status is 1

    Examples:
      | state                                   | code                     | status  |
      | no meta checkout                        | meta_missing             | missing |
      | no root "meta.md"                       | instruction_file_missing | missing |
      | an uninitialized child                  | child_uninitialized      | wrong   |
      | a missing gitignore entry               | gitignore_entry          | missing |
      | a missing justfile recipe               | recipe_missing           | missing |

  @R-META-015
  Scenario: A missing override file and a missing gates entry are warnings
    Given a meta checkout with no "AGENTS.override.md" and a child with no gates entry
    When "check" is run
    Then both are reported as warnings
    And the exit status is 0

  @R-META-015
  Scenario: The setup check reports a missing meta block when a gitmodules exists
    Given a work root with a gitmodules and no meta block
    When the setup check runs its meta area
    Then one "meta-block" item is "missing"

  @R-META-015
  Scenario: A clean check is one meta-check item that is present
    Given a complete meta checkout
    When the setup check runs its meta area
    Then one "meta-check" item is "present"

  @R-META-016
  Scenario: A missing inbox folder of a known agent's existing home is created
    Given a known agent whose home exists and whose inbox folder is missing
    When "check" is run
    Then the inbox folder exists
    And the result lists its path under "created"

  @R-META-016
  Scenario: A dry run lists the inbox it would create and creates nothing
    Given a known agent whose home exists and whose inbox folder is missing
    When "check --dry-run" is run
    Then the result lists its path under "would_create"
    And the inbox folder does not exist

  @R-META-016
  Scenario: A missing home is an inbox_unusable finding and no home is created
    Given a known agent with no home folder
    When "check" is run
    Then an "inbox_unusable" item with status "wrong" names that agent
    And no home is created

  @R-META-016
  Scenario: An existing inbox is never changed
    Given a known agent whose inbox holds a file
    When "check" is run
    Then the inbox and its file are unchanged

  @R-META-017
  Scenario: A fleet key that differs from the fleets file key is an error naming both and the file
    Given a tracked fleet-config.yaml with fleet key "one" and a per-user fleets.yaml key "two"
    When the configuration is read
    Then the error names "one", "two", and the file

  @R-META-017
  Scenario: The per-user file points to the tracked folder
    Given a per-user fleets.yaml entry that points to the tracked folder
    When the configuration is read
    Then the configuration comes from the tracked folder
    And no second copy is read

  @R-META-017
  Scenario: Machine state stays outside the tracked folder
    Given a meta fleet in use
    When the daemon writes a lock and a backup
    Then they are under the state folder for the fleet
    And none is under the tracked folder
