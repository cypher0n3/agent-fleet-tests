Feature: Library state, live configuration, and derived values
  As an agent that runs tools with state machines and long-running services
  I want closed state sets, live configuration, and values taken from the environment
  So that one call does one action and no state is guessed

  @R-LIB-060
  Scenario: A requested state outside the allowed set is refused and writes nothing
    Given a stored item whose state allows only some next states
    When I request a transition to a state that is not allowed from it
    Then the error code is transition_refused
    And the error names the subject, the current state, the requested state, and the allowed states sorted
    And the stored state is unchanged

  @R-LIB-060
  Scenario: A transition that a later call can clear exits 10
    Given a stored item whose requested transition is refused until another change happens
    When I request that transition
    Then the exit code is 10

  @R-LIB-060
  Scenario: A stored value outside the states is refused and the file is unchanged
    Given a file whose state field holds a value that is no state and no near miss
    When I run a command that reads it
    Then the error code is state_unknown_value
    And the error names the subject, the value, and the allowed states
    And the file is unchanged

  @R-LIB-060
  Scenario: A state name in the wrong case is repaired before refusal
    Given a file whose state field holds a state name in upper case
    When a mutating command loads it
    Then the state is read as the lowercase state

  @R-LIB-060
  Scenario: Every machine's published table matches its code
    Given the published machine items in the specification
    When the gate compares them with the machine tables in the code
    Then the states, transitions, and waiting states are equal

  @R-LIB-060
  Scenario: A non-final state with no way out is reported by the table test
    Given a machine table with a non-final state that has no transition and no waiting entry
    When the table test runs
    Then it reports that state as a defect

  @R-LIB-061
  Scenario Outline: A herdr status maps to one normalized seat state with its cause
    Given a herdr row whose status is "<herdr>"
    When the seat state is normalized
    Then the state is <state> and the cause is <cause>

    Examples:
      | herdr   | state   | cause          |
      | working | working | none           |
      | idle    | ready   | none           |
      | done    | ready   | none           |
      | blocked | blocked | dialog         |
      | unknown | unknown | unclassified   |

  @R-LIB-061
  Scenario: A missing state field is unknown with the cause missing_field
    Given a herdr row with no state field
    When the seat state is normalized
    Then the state is unknown and the unknown cause is missing_field

  @R-LIB-061
  Scenario: Any other status string is unknown and the raw string is kept
    Given a herdr row whose status is a string herdr does not define
    When the seat state is normalized
    Then the state is unknown and the cause is unclassified
    And herdr_status holds the raw string

  @R-LIB-061
  Scenario: A pane with no agent listed is unknown
    Given a pane with no agent listed
    When the seat state is normalized
    Then the state is unknown and the cause is pane_without_agent

  @R-LIB-061
  Scenario: A ready seat whose screen matches the blocked pattern is blocked
    Given a ready seat whose screen matches the harness's blocked pattern
    When the seat state is normalized with the screen
    Then the state is blocked and the cause is screen_pattern

  @R-LIB-061
  Scenario: A ready watcher seat with an in-progress task is blocked
    Given a ready watcher seat and an in-progress task assigned to it
    When the seat state is normalized with the task list
    Then the state is blocked and the cause is idle_with_work

  @R-LIB-061
  Scenario: A missing override skips its step
    Given a ready seat and no screen override
    When the seat state is normalized
    Then the state is ready

  @R-LIB-061
  Scenario: A send is refused to a blocked or unknown target
    Given a seat in the blocked state
    When a tool sends to it
    Then the send is refused

  @R-LIB-062
  Scenario: A grant starts on first use
    Given a grant in the status granted
    When the grant is used for the first time
    Then its stored status is started

  @R-LIB-062
  Scenario Outline: A grant ends as expired or revoked and then stays
    Given a grant in the status <from>
    When <event> happens
    Then its stored status is <to>
    And no further transition is allowed

    Examples:
      | from    | event            | to      |
      | granted | window_end       | expired |
      | started | window_end       | expired |
      | granted | operator_removes | revoked |
      | started | operator_removes | revoked |

  @R-LIB-062
  Scenario: A grant's status lives only in the monitor state file
    Given a grant recorded by the monitor
    When I read the policy file and the monitor state file
    Then the status appears only in the grants map of the monitor state file

  @R-LIB-063
  Scenario: State is read from the stored field and not rebuilt from a log
    Given a stored item whose log entries disagree with its stored state
    When I read the item's state
    Then the state is the stored value

  @R-LIB-063
  Scenario: A counter or a time is not a state
    Given the machine tables of the suite
    When I list their states
    Then no state is named for a count or a time

  @R-LIB-064
  Scenario: A changed policy file is picked up before the next action without a restart
    Given a running tool with a valid policy file
    When the file is edited to a new valid content and the next action is about to fire
    Then the action uses the new content

  @R-LIB-064
  Scenario: An invalid edit keeps the last good generation and reports the error
    Given a running tool with a valid configuration
    When the file is edited to invalid content
    Then the tool keeps using the last good content
    And a degraded condition and a log entry name the file and the cause

  @R-LIB-064
  Scenario: A later valid edit clears the error
    Given a running tool that reports a degraded condition for an invalid file
    When the file is edited to valid content
    Then the new content is applied and the degraded condition is cleared

  @R-LIB-064
  Scenario: A new generation is applied whole
    Given a running tool and a file whose new content is valid in one part and invalid in another
    When the tool reloads
    Then none of the new content is applied

  @R-LIB-064
  Scenario: A restart-only setting is reported as pending and not applied
    Given a running tool and a setting the schema marks x-restart-only
    When the file is edited to change that setting
    Then the old value stays in force
    And the tool reports the key as pending a restart

  @R-LIB-064
  Scenario: A file whose time and size are unchanged is not reloaded
    Given a running tool with a loaded file
    When the next action is about to fire and the file's time and size are unchanged
    Then the file is not read again

  @R-LIB-065
  Scenario: Leaving blocked clears the blocked reason and reports it
    Given a task in the status blocked with a blocked reason
    When I change its status to in_progress
    Then the blocked reason is cleared
    And a derived note names the cleared field

  @R-LIB-065
  Scenario: Done releases the claim and reports it
    Given a claimed task
    When I change its status to done
    Then the claim is released
    And a derived note reports it

  @R-LIB-065
  Scenario: Reopening clears what done set
    Given a done task
    When I reopen it
    Then the fields that done set are cleared
    And a derived note reports each

  @R-LIB-065
  Scenario: Contradictory values in one request are refused as a usage error
    Given a task
    When I set the status in_progress together with a blocked reason
    Then the exit code is 2
    And the task is unchanged

  @R-LIB-066
  Scenario: A message over the inline limit is delivered in the same call
    Given a message longer than the inline limit
    When I send it in one call
    Then it is delivered to the same target as an inbox file with a pointer or as ordered parts
    And a note reports the handling

  @R-LIB-066
  Scenario: A switch alias is resolved and reported and not refused
    Given a command that is given a switch by a synonym
    When I run it
    Then it runs once with the canonical switch
    And a normalized note reports the alias

  @R-LIB-066
  Scenario: A real contradiction is still refused
    Given a command given two values that contradict each other
    When I run it
    Then the exit code is 2
    And nothing is changed

  @R-LIB-067
  Scenario: The caller pane comes from the environment
    Given the environment variable for the pane is set
    When a tool runs
    Then it takes the pane from the environment and has no switch for it

  @R-LIB-067
  Scenario: A caller outside any pane is shown as @ext
    Given no pane variable in the environment
    When a tool runs as a service
    Then the caller pane is shown as @ext

  @R-LIB-067
  Scenario: The strongest source names the caller
    Given the agent variable and the pane both name the same agent
    When a tool asks for the caller
    Then the caller is that agent

  @R-LIB-067
  Scenario: Two sources that name different agents are refused
    Given the agent variable names one agent and the pane names another
    When a tool asks for the caller
    Then the tool refuses naming each source and agent
    And nothing is written

  @R-LIB-067
  Scenario: A source that cannot answer is skipped with a note
    Given no pane and an agent home that names the caller
    When a tool asks for the caller
    Then the caller comes from the agent home
    And a note reports the skipped source

  @R-LIB-067
  Scenario: The fleet comes from the first source that has it
    Given the fleet variable and the configuration's fleet key hold different names
    When a tool resolves the fleet
    Then the variable's name is used

  @R-LIB-067
  Scenario: A fallback value is reported as defaulted
    Given the work root variable is unset
    When a tool resolves the work root by walking up from the working directory
    Then a defaulted note reports it

  @R-LIB-067
  Scenario: A value that cannot be derived gives an error naming the variable to set
    Given no source gives the fleet
    When a tool needs the fleet
    Then the exit code is 2
    And the error subject names the environment variable to set

  @R-LIB-067
  Scenario: A given value is never replaced by a derived one
    Given a derivable value passed by the caller
    When a tool runs
    Then the caller's value is used
