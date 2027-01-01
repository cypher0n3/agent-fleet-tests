Feature: Agent tool and harness definitions
  As a fleet operator
  I want one tool to launch, relaunch, stop, check, and rename agents from harness data
  So that every agent starts the same way and the guard stops the wrong caller

  @R-CFG-013
  Scenario: A harness with no definition cannot start
    Given an agent entry whose harness has no definition in the shipped harness definitions
    When the user launches that agent
    Then the launch is refused
    And no start command is issued

  @R-CFG-013
  Scenario: A harness definition is data only
    Given the shipped harness definitions
    When a definition is read
    Then it holds only the closed set of definition fields and no code

  @R-CFG-013
  Scenario: A harness definition with an unknown field is refused
    Given a harness definition with the field "script"
    When the shipped harness definitions are validated
    Then validation fails
    And the error names the field "script"

  @R-CFG-013
  Scenario: The fleet configuration holds no harness definitions
    Given a fleet configuration that has a "harnesses" key
    When the configuration is validated
    Then validation fails
    And the error names the key "harnesses"

  @R-CFG-014
  Scenario Outline: A dry run of launch, relaunch, or stop prints the commands and changes nothing
    Given a known agent and a caller allowed to run the command
    When the caller runs "agent <command> NAME --dry-run"
    Then the output holds the generated commands and the check results
    And no pane, file, or record changed

    Examples:
      | command  |
      | launch   |
      | relaunch |
      | stop     |

  @R-CFG-014
  Scenario: The agent temp command records a live seat that has no entry
    Given a live seat that has no entry in the agents map
    When the caller runs "agent temp NAME"
    Then the seat is recorded as a temp agent
    And the row it wrote is printed

  @R-CFG-014
  Scenario: The agent check command lists faults first and counts the rest
    Given a fleet with one fault and several agents that need no action
    When the user runs "agent check" with no agent name
    Then the fault is listed first
    And the other agents are counted and not listed

  @R-CFG-014
  Scenario: A configured captain may launch its agent
    Given an agent whose configured captain is the caller
    When the caller launches the agent
    Then the launch proceeds past the caller guard

  @R-CFG-014
  Scenario: The quartermaster may launch any agent
    Given a quartermaster as the caller and an agent that is not a captain
    When the caller launches the agent
    Then the launch proceeds past the caller guard

  @R-CFG-014
  Scenario: An unrelated agent is refused with the allowed actors named
    Given a caller that is not the agent's captain, the quartermaster, the admiral, or the operator
    When the caller stops the agent
    Then the command is refused
    And the refusal names each allowed actor
    And the refusal gives the command "fleet_agents.py agent stop NAME"

  @R-CFG-014
  Scenario: Only the quartermaster, admiral, or operator may launch a captain
    Given an agent that is a captain and a caller that is not the quartermaster, the admiral, or the operator
    When the caller launches the captain
    Then the command is refused

  @R-CFG-014
  Scenario: A dry run prints the commands and the checks and changes nothing
    Given a stopped agent with a complete entry
    When the user runs "agent launch" with "--dry-run"
    Then the output holds the generated commands and the check results
    And no pane, tab, or file changes

  @R-CFG-014
  Scenario: A dry run of stop changes nothing
    Given a running agent
    When the user runs "agent stop" with "--dry-run"
    Then the output holds the generated commands
    And the agent keeps running

  @R-CFG-014
  Scenario: Launch refuses an already running agent
    Given an agent that is already running
    When the caller launches the agent
    Then the launch is refused
    And nothing is started

  @R-CFG-014
  Scenario: Launch with no allocation room is refused
    Given an agent whose start has no backend with room
    When the caller launches the agent
    Then the launch fails with "allocation_refused" and reason "target_not_ready"
    And the exit status is 14

  @R-CFG-014
  Scenario: Launch names the session through the harness naming command
    Given a stopped agent whose harness has a naming command
    When the caller launches the agent
    Then the naming line is sent once with the agent's name
    And only a send with result "sent" counts

  @R-CFG-014
  Scenario: The tool never answers a trust dialog
    Given a harness that shows a trust dialog on a start in an unrecorded home
    When the caller launches the agent
    Then the launch stops with "needs_trust" and reason "target_not_ready"
    And the exit status is 14
    And the agent is left up with no naming line sent
    And the report holds the command to run after the dialog is accepted

  @R-CFG-014
  Scenario: Agent temp records a live agent that has no entry
    Given a live seat with no entry
    When the caller runs "agent temp" for it
    Then the output prints the row it wrote

  @R-CFG-014
  Scenario: Another fleet's temp row is moved only by the quartermaster or operator
    Given a temp row that belongs to another fleet and a caller that is a plain agent
    When the caller runs "agent temp" for the seat
    Then the command is refused

  @R-CFG-014
  Scenario: Entry add refuses an existing name
    Given an agent entry named "scout"
    When the user runs "entry add" for "scout"
    Then the command is refused
    And the error names "entry set"

  @R-CFG-014
  Scenario: Entry commands refuse an unknown name and list the known ones
    Given agents "scout" and "pilot"
    When the user runs "entry show" for "ghost"
    Then the command is refused
    And the error lists "scout" and "pilot"

  @R-CFG-014
  Scenario: Entry list shows each entry's resolved home and inbox
    Given two agent entries
    When the user runs "entry list"
    Then each listed entry shows its resolved home and inbox

  @R-CFG-014
  Scenario: A refused change leaves the file untouched
    Given a fleet configuration file
    When the user runs "entry set" with a value that fails validation
    Then the command is refused
    And the file is byte for byte unchanged

  @R-CFG-014
  Scenario: A change keeps comments and untouched keys
    Given a fleet configuration file with comments
    When the user runs "entry set" with a valid value
    Then the file holds the new value
    And the comments and every other key are unchanged

  @R-CFG-014
  Scenario: An ephemeral lifetime refuses the whole write
    Given a fleet configuration file
    When the user runs "entry set" with the key "lifetime" and the value "ephemeral"
    Then the command is refused
    And the file is unchanged

  @R-CFG-015
  Scenario: Relaunch resumes the session by default
    Given an idle agent with a known session id
    When the caller relaunches the agent
    Then the new start carries the session arguments with that id
    And the result reports "session_type" "resumed"

  @R-CFG-015
  Scenario: A clean relaunch starts a fresh session
    Given an idle agent with a known session id
    When the caller relaunches the agent with "--clean"
    Then the new start carries no session arguments
    And no quit line is read
    And the result reports "session_type" "clean"

  @R-CFG-015
  Scenario: A relaunch with an id given resumes that id
    Given an idle agent with a different known session id
    When the caller relaunches the agent with "--session" and an id
    Then the new start resumes the id given

  @R-CFG-015
  Scenario: A relaunch with no id found starts clean with a note
    Given an idle agent with no known session id and a harness that gives no quit line
    When the caller relaunches the agent
    Then the relaunch is not refused
    And the result carries the "clean_fallback" note
    And the result reports "session_type" "clean"

  @R-CFG-015
  Scenario: The quit line id is read after the exit and replaces the stored id
    Given an idle agent whose stored id is A and whose exit prints a quit line with id B
    When the caller relaunches the agent
    Then the new start resumes id B
    And "old_session" is B

  @R-CFG-015
  Scenario: The quit line may follow a shell prompt prefix
    Given a pane whose start echo is followed by a quit line behind a shell prompt prefix
    When the caller relaunches the agent
    Then the id in the quit line is read

  @R-CFG-015
  Scenario: A quit line before the start echo does not count
    Given a pane with a quit line that sits above the last start echo
    When the caller relaunches the agent
    Then that quit line's id is not used

  @R-CFG-015
  Scenario: A working agent is refused a relaunch
    Given an agent whose status is working
    When the caller relaunches the agent
    Then the relaunch is refused
    And nothing is exited

  @R-CFG-015
  Scenario: An agent with text in its input box is refused a relaunch
    Given an idle agent whose input box holds text
    When the caller relaunches the agent
    Then the relaunch is refused
    And nothing is exited

  @R-CFG-015
  Scenario: A queued exit is not a successful exit
    Given an idle agent whose exit send returns a queued result
    When the caller relaunches the agent
    Then the relaunch does not count the exit as sent

  @R-CFG-015
  Scenario: A relaunch that runs out of time reports the last working step
    Given an idle agent that does not exit within the exit bound
    When the caller relaunches the agent
    Then the report names the last step that worked
    And the report lists the remaining commands with "old_session" and "new_session"

  @R-CFG-015
  Scenario: A stored session is never null in a result
    Given a launch that confirms a start
    When the result is printed
    Then "old_session" and "new_session" are each an id or "unknown"

  @R-CFG-015
  Scenario: A dry run prints "pending" when only the exit line would give the id
    Given an idle agent with no known id and a harness with a quit line
    When the caller relaunches the agent with "--dry-run"
    Then "new_session" is "pending"
    And nothing is changed

  @R-CFG-015
  Scenario: A younger pending session refuses the relaunch
    Given a seat whose session is "pending" for less than the exit bound
    When the caller relaunches the agent
    Then the relaunch is refused with "session_pending" and exit status 10
    And nothing is closed

  @R-CFG-016
  Scenario: Agent check reports a live agent with no entry
    Given a live agent in an agent home with no entry
    When the user runs "agent check"
    Then the difference "unlisted" is reported
    And the exit status is 1

  @R-CFG-016
  Scenario: Agent check reports a wrong harness
    Given a live agent whose harness differs from its entry
    When the user runs "agent check"
    Then the difference "wrong_harness" is reported
    And the exit status is 1

  @R-CFG-016
  Scenario: Agent check reports a wrong home
    Given a live agent running outside its entry's home
    When the user runs "agent check"
    Then the difference "wrong_home" is reported
    And the exit status is 1

  @R-CFG-016
  Scenario: Agent check reports an unmapped folder without stopping
    Given an agent folder with no entry
    When the user runs "agent check"
    Then the difference "unmapped" is reported with its folder
    And the check continues to the other agents
    And the exit status is 1

  @R-CFG-016
  Scenario: Agent check reports a mapped agent that is not running as information
    Given an entry whose agent is not running
    When the user runs "agent check"
    Then the difference "not_running" is reported
    And the exit status is 0

  @R-CFG-016
  Scenario: Agent check lists model and effort as unverified
    Given a running agent whose entry sets a model and an effort
    When the user runs "agent check"
    Then the model and the effort are listed as "unverified"

  @R-CFG-016
  Scenario: Agent check prints faults first and counts the rest
    Given one fault and several agents with no difference
    When the user runs "agent check" without "--all"
    Then the fault is printed first
    And the rest are counted and not listed

  @R-CFG-017
  Scenario: Trust is proved on the main checkout before it is granted
    Given a harness record that lists the main checkout and does not list a new home
    When the caller launches the agent with "--trust"
    Then the record gains an entry for the home
    And the result carries "trust_grant" with action "write"

  @R-CFG-017
  Scenario: An ancestor of the main checkout does not count as proof
    Given a harness record that lists only a parent of the main checkout
    When the caller launches the agent with "--trust"
    Then the launch is refused
    And the error names the main checkout, the kind, and the record
    And the record is unchanged

  @R-CFG-017
  Scenario: A missing record is no proof
    Given a harness whose trust record does not exist
    When the caller launches the agent with "--trust"
    Then the launch is refused
    And nothing is written

  @R-CFG-017
  Scenario: An unparsable record is no proof
    Given a harness whose trust record cannot be parsed
    When the caller launches the agent with "--trust"
    Then the launch is refused
    And the record is unchanged

  @R-CFG-017
  Scenario: A home that is already trusted reports so
    Given a home that the harness record already lists
    When the caller launches the agent with "--trust"
    Then the result carries "trust_grant" with action "already trusted"
    And the record is unchanged

  @R-CFG-017
  Scenario: A harness with the trust flag in its start arguments gets nothing written
    Given a harness whose start arguments pass the trust flag
    When the caller launches the agent with "--trust"
    Then the result carries "trust_grant" with action "flag"
    And no record is written

  @R-CFG-017
  Scenario: A harness with no trust step reports none needed
    Given a harness whose trust step is "none" with no flag
    When the caller launches the agent with "--trust"
    Then the result carries "trust_grant" with action "none needed"

  @R-CFG-017
  Scenario: Trust is not granted without the trust switch
    Given a harness record that lacks the home
    When the caller launches the agent without "--trust"
    Then the record is unchanged

  @R-CFG-017
  Scenario: A dry run stops before the trust write
    Given a harness record that lacks the home and proves the main checkout
    When the caller launches the agent with "--trust" and "--dry-run"
    Then the record is unchanged

  @R-CFG-017
  Scenario: An existing codex entry with another value is refused
    Given a codex record with an exact entry for the home whose value is not trusted
    When the caller launches the agent with "--trust"
    Then the launch is refused
    And the record is unchanged

  @R-CFG-017
  Scenario: A cursor record form is refused rather than guessed
    Given a harness whose trust record form is the cursor marker
    When the caller launches the agent with "--trust"
    Then the launch is refused
    And nothing is written

  @R-CFG-017
  Scenario: The system log records the trust grant before the start
    Given a harness record that proves the main checkout and lacks the home
    When the caller launches the agent with "--trust"
    Then the system log holds an "agent_trust" line with the agent, home, and record
    And the line comes before the start

  @R-CFG-018
  Scenario: A relaunch with a missing session file is refused before any exit is sent
    Given an up relaunch whose session id is known, whose home differs from the seat's working folder, and whose session file is missing
    When the caller relaunches the agent
    Then the relaunch is refused before any exit is sent
    And the error names the path at fault and the remedy

  @R-CFG-018
  Scenario: A planned move for a harness with no session files stops before the exit
    Given an agent whose harness has start-folder scope, no session files, and a seat outside its home
    When the caller relaunches the agent
    Then the relaunch stops before the exit
    And the error says nothing was closed and names "agent relaunch NAME --clean"

  @R-CFG-018
  Scenario: A dry run shows the planned session move
    Given an up relaunch that would move a session from the old folder to the home
    When the caller relaunches the agent with "--dry-run"
    Then the output holds "session_move" with "from" and "to"
    And no file moves

  @R-CFG-018
  Scenario: The session files move to the configured home
    Given an up relaunch of an agent running outside its home with a known UUID session id
    When the relaunch confirms the start
    Then the session file now sits in the home's transcripts folder
    And the result holds "moved" with "from" and "to"

  @R-CFG-018
  Scenario: A session id that is not a UUID stops the move
    Given an up relaunch whose session id is not an 8-4-4-4-12 hex id
    When the caller relaunches the agent
    Then the move stops and no session file is renamed

  @R-CFG-018
  Scenario: An existing target stops the move
    Given an up relaunch whose target session file already exists
    When the caller relaunches the agent
    Then the move stops
    And the existing target file is not overwritten

  @R-CFG-018
  Scenario: Several source matches stop the move naming each match
    Given a session id found in two source folders
    When the caller relaunches the agent
    Then the move stops
    And the error names each match

  @R-CFG-018
  Scenario: A clean relaunch moves no session
    Given an agent running outside its home
    When the caller relaunches the agent with "--clean"
    Then no session file moves

  @R-CFG-018
  Scenario: A failed start after the exit reports the resume remedy
    Given an up relaunch whose start is not confirmed after the exit
    When the relaunch finishes
    Then the outcome is failed with "session_type" "resumed"
    And the exit status is 14
    And the remedy is "agent relaunch NAME --session ID"

  @R-CFG-018
  Scenario: Memory is copied where the harness keeps it
    Given a running claude agent whose memory folder holds a file and whose target folder lacks it
    When the caller relaunches the agent
    Then the target folder holds the file
    And the result holds "memory" with "from", "to", and the copied path

  @R-CFG-018
  Scenario: An existing memory file is kept and never overwritten
    Given a memory source file whose content differs from the existing target file
    When the caller relaunches the agent
    Then the target file keeps its content
    And the result lists the file under "kept"

  @R-CFG-018
  Scenario: Memory copy never changes its sources
    Given a memory source file
    When the memory is copied
    Then the source file is unchanged

  @R-CFG-018
  Scenario: A harness with no memory setting copies nothing
    Given a harness whose session files hold no memory folder
    When the caller relaunches the agent
    Then no memory is copied

  @R-CFG-018
  Scenario: A dry run shows the planned memory copy
    Given a running claude agent with memory to copy
    When the caller relaunches the agent with "--dry-run"
    Then the output holds "memory_copy"
    And nothing is copied

  @R-CFG-019
  Scenario: Rename moves the home, the map entry, and the open tasks
    Given an agent "scout" with a home, a map entry, and an open task assigned to it
    When the user runs "entry rename" from "scout" to "ranger"
    Then the home folder is "ranger" with its "AGENTS.md" and inbox carried over
    And the map key is "ranger"
    And the open task is assigned to "ranger"

  @R-CFG-019
  Scenario: Rename updates policy fields that name the agent
    Given an agent named as a quartermaster in the policy
    When the user renames the agent
    Then the policy's quartermasters list holds the new name

  @R-CFG-019
  Scenario: A dry run plans and checks and changes nothing
    Given an agent "scout"
    When the user runs "entry rename" with "--dry-run"
    Then the output lists the steps with "dry_run" true
    And no folder, map, policy, or task changes

  @R-CFG-019
  Scenario: A running agent is refused naming the stop command
    Given an agent that is running
    When the user runs "entry rename" for it
    Then the rename is refused
    And the error names "agent stop OLD"
    And nothing is written

  @R-CFG-019
  Scenario: A new name equal to a lane is refused
    Given a lane "builders" and an agent "scout"
    When the user renames "scout" to "builders"
    Then the rename is refused and nothing is written

  @R-CFG-019
  Scenario: A new name that is already held is refused
    Given agents "scout" and "pilot"
    When the user renames "scout" to "pilot"
    Then the rename is refused and nothing is written

  @R-CFG-019
  Scenario: A new home that exists while the old exists is refused
    Given an agent "scout" whose home exists and a folder "ranger" that exists
    When the user renames "scout" to "ranger"
    Then the rename is refused and nothing is written

  @R-CFG-019
  Scenario: An in-progress claim refuses the rename
    Given an agent holding an in-progress task
    When the user renames the agent
    Then the rename is refused and nothing is written

  @R-CFG-019
  Scenario: The home is renamed back when the map write fails
    Given a rename whose map write fails after the home was renamed
    When the rename runs
    Then the home folder has its old name again

  @R-CFG-019
  Scenario: Rename logs each step with old, new, and count
    Given an agent with a home, a map entry, a policy mention, and an open task
    When the user renames the agent
    Then the system log holds "agent_rename_move", "agent_rename_map", "agent_rename_policy", and "agent_rename_board"
    And each line holds "old", "new", and "count"

  @R-CFG-019
  Scenario: The rename output names the relaunch command
    Given an agent renamed to "ranger"
    When the rename finishes
    Then the output holds "relaunch" with "fleet_agents.py agent launch ranger"

  @R-CFG-019
  Scenario: A repeat of a partial rename skips the steps already done
    Given an agent whose rename stopped after some steps
    When the user repeats the same rename
    Then steps already in their end state are skipped

  @R-CFG-020
  Scenario: A user relaunches an agent from its own pane with no arguments
    Given a named herdr agent pane
    When the user runs "agent-relaunch" with no arguments
    Then the command asks nothing
    And it starts a detached "agent relaunch" with "--clean" for that agent
    And the agent returns with a clean context

  @R-CFG-020
  Scenario: The agent's model and reasoning level are kept
    Given a named herdr agent pane whose harness records a current model and a reasoning level
    When the user runs "agent-relaunch"
    Then the detached relaunch carries that model and that reasoning level

  @R-CFG-020
  Scenario: One line is printed before the quit
    Given a named herdr agent pane
    When the user runs "agent-relaunch"
    Then one line is printed before the agent quits
    And the line says a clean relaunch, the model kept, and the log path

  @R-CFG-020
  Scenario: A log is written under the state folder
    Given a named herdr agent pane
    When the user runs "agent-relaunch"
    Then a log exists under the "agent-fleet/relaunch" folder of the XDG state home

  @R-CFG-020
  Scenario: A failure leaves a shell prompt and the reason
    Given a named herdr agent pane where a relaunch step fails
    When the user runs "agent-relaunch"
    Then the pane is left at a shell prompt
    And the reason is printed and logged

  @R-CFG-020
  Scenario: The command works outside any fleet
    Given a named herdr agent pane with no fleet entry for the agent
    When the user runs "agent-relaunch"
    Then the agent's name, harness, and pane come from herdr
    And the relaunch is started

  @R-CFG-020
  Scenario: The relaunch survives the exit of the agent that started it
    Given a named herdr agent pane
    When the user runs "agent-relaunch"
    Then the relaunch runs in a detached new session

  @R-CFG-020
  Scenario: The caller is found from the pane id
    Given the pane id variable names a herdr agent pane
    When the user runs "agent-relaunch"
    Then the agent relaunched is the one in that pane

  @R-CFG-021
  Scenario: An agent relaunches itself
    Given an agent calling the agent tool on its own name
    When it runs "agent relaunch" on itself through the self-relaunch entry point
    Then the relaunch proceeds

  @R-CFG-021
  Scenario Outline: An agent may take no other action on itself
    Given an agent calling the agent tool on its own name
    When it runs "agent <action>" on itself
    Then the command is refused
    And the refusal names each allowed actor

    Examples:
      | action |
      | launch |
      | stop   |

  @R-CFG-022
  Scenario: Each harness definition records where to read the current model
    Given the shipped harness definitions
    When each definition is read
    Then each holds a "current" record that names either a file with model and effort fields or a screen pattern with model and effort groups

  @R-CFG-022
  Scenario: A current record names a file or a screen and never both
    Given a harness definition whose "current" record holds both "file" and "screen"
    When the shipped harness definitions are validated
    Then validation fails

  @R-CFG-022
  Scenario: A harness with no current record cannot keep its model
    Given a named herdr agent pane whose harness has no "current" record
    When the user runs "agent-relaunch"
    Then the command refuses before quitting
    And the error names the harness
    And nothing changes

  @R-CFG-022
  Scenario: The reasoning level is one field
    Given a harness definition whose "current" record names the model and the effort
    When the current settings are read
    Then the model and the effort from the record are reported, the effort as the one reasoning level

  @R-CFG-024
  Scenario: A harness with a reader reports subagents read-only
    Given a claude seat with a session process record and a subagent meta file without "finished: true"
    When the agent's subagents are read
    Then the subagent is reported as running
    And no record file is changed

  @R-CFG-024
  Scenario: A finished subagent with a pending background command is waiting
    Given a subagent meta file with "finished: true" and a background command with no completion notice
    When the agent's subagents are read
    Then the subagent is reported as waiting

  @R-CFG-024
  Scenario: Any other subagent does not count
    Given a subagent meta file with "finished: true" and no pending background command
    When the agent's subagents are read
    Then the subagent is not counted

  @R-CFG-024
  Scenario: A subagent whose session process is dead does not count as running
    Given a subagent meta file without "finished: true" whose session process is not alive
    When the agent's subagents are read
    Then the subagent is not reported as running

  @R-CFG-024
  Scenario: A last record that is an unanswered tool call stays running
    Given a quiet subagent whose last record is an unanswered tool call
    When the agent's subagents are read
    Then the subagent is reported as running

  @R-CFG-024
  Scenario: Every other harness reports subagents as unknown
    Given a harness with no subagent reader
    When the agent's subagents are read
    Then the subagents are reported as "unknown"

  @R-CFG-031
  Scenario: The herdr kind defaults to the harness name
    Given a harness definition with no "herdr_kind"
    When the start command is generated
    Then the "--kind" value is the harness name

  @R-CFG-031
  Scenario: A herdr kind overrides the harness name
    Given a harness definition whose "herdr_kind" differs from its name
    When the start command is generated
    Then the "--kind" value is the "herdr_kind" value

  @R-CFG-012
  Scenario: The agent name in the start command is lowercase
    Given an agent entry written as "Scout"
    When the start command is generated
    Then the name passed to "herdr agent start" is "scout"

  @R-CFG-032
  Scenario: A goal record names the command and the required plugin
    Given a harness definition with a goal record holding a command, a plugin it requires, and a probe
    When the shipped harness definitions are validated
    Then validation passes

  @R-CFG-032
  Scenario: A goal record without a command is refused
    Given a harness definition whose goal record has no "command"
    When the shipped harness definitions are validated
    Then validation fails
    And the error names the key "command"

  @R-CFG-032
  Scenario: A harness with no goal record does not support goals
    Given a harness definition with no goal record
    When dispatch with "--goal" is checked for that harness
    Then goals are reported as not supported

  @R-CFG-032
  Scenario: The probe passes when an output line equals the required plugin
    Given a goal record whose probe prints a line equal to the required plugin
    When the setup check runs the probe
    Then the plugin is reported as present

  @R-CFG-032
  Scenario: The probe line may end with a version
    Given a goal record whose probe prints the required plugin followed by "@1.2.3"
    When the setup check runs the probe
    Then the plugin is reported as present

  @R-CFG-032
  Scenario: A probe line that only contains the plugin name does not pass
    Given a goal record whose probe prints a line that has the required plugin as a substring
    When the setup check runs the probe
    Then the plugin is not reported as present

  @R-CFG-032
  Scenario: No probe leaves the plugin unverified and not a failure
    Given a goal record with a required plugin and no probe
    When the setup check runs
    Then the plugin is reported as "unverified"
    And the check does not fail for it

  @R-CFG-032
  Scenario: The probe runs without a shell
    Given a goal record whose probe is an argument list
    When the setup check runs the probe
    Then the probe is started directly from the argument list

  @R-CFG-033
  Scenario: A harness definition holds a model command and an effort command
    Given a harness definition with "model_command" "/model {model}" and "effort_command" "/effort {effort}"
    When the harness definitions are validated
    Then validation passes

  @R-CFG-033
  Scenario: A model command without a leading slash is refused
    Given a harness definition with "model_command" "model {model}"
    When the harness definitions are validated
    Then validation fails
    And the error names the harness and the key "model_command"

  @R-CFG-033
  Scenario: A model command without its placeholder is refused
    Given a harness definition with "model_command" "/model"
    When the harness definitions are validated
    Then validation fails
    And the error names the harness and the key "model_command"

  @R-CFG-033
  Scenario: An effort command without its placeholder is refused
    Given a harness definition with "effort_command" "/effort {model}"
    When the harness definitions are validated
    Then validation fails
    And the error names the harness and the key "effort_command"

  @R-CFG-033
  Scenario: The shipped pi and grok definitions hold both commands
    Given the shipped harness definitions
    When the "pi" and "grok" definitions are read
    Then the "pi" definition holds "/model {model}" and "/thinking {effort}"
    And the "grok" definition holds "/model {model}" and "/effort {effort}"
