Feature: Backend registry, allocation, status, and the registry tool
  The host-wide registry lists local and cloud backends; allocation is enforced at seat start;
  status lives in the seats file; one tool manages the registry.

  @R-BND-001
  Scenario: The registry lists a local and a cloud backend with notes
    Given a registry with a local backend "box" and a cloud backend "plan" that each carry notes
    When the operator runs the registry tool "list"
    Then the output lists both backends with their lanes and notes

  @R-BND-001
  Scenario: A clean registry entry validates
    Given a registry whose cloud entry holds no key and no account identifier
    When the operator runs the registry tool "validate"
    Then the exit status is 0

  @R-BND-002
  Scenario: A lane limit without a ruling is refused
    Given a registry with a backend "box" and no limit for fleet "alpha"
    When the operator sets a limit of 2 for fleet "alpha" on "box" with no ruling
    Then the exit status is nonzero
    And the registry is unchanged

  @R-BND-002
  Scenario: A lane limit with a ruling is recorded
    Given a registry with a backend "box" and no limit for fleet "alpha"
    When the operator sets a limit of 2 for fleet "alpha" on "box" with a ruling
    Then the registry lists a limit of 2 for fleet "alpha" on "box" with that ruling

  @R-BND-003
  Scenario: An agent whose entry names a readable local backend is local
    Given an agent entry whose backend names a readable local registry entry
    When the agent is classified
    Then the agent is local

  @R-BND-003
  Scenario Outline: Every other agent is cloud
    Given an agent whose backend condition is "<condition>"
    When the agent is classified
    Then the agent is cloud

    Examples:
      | condition                |
      | names a cloud entry      |
      | has no entry             |
      | has no backend           |
      | has an unreadable registry |

  @R-BND-004
  Scenario: A seat start with no room is refused with target not ready
    Given a backend with an allocation of 1 for the fleet and one live agent recorded there
    When another agent of the fleet is launched
    Then the exit status is 14
    And the message names the allocation, the live agents, and the quartermaster to ask

  @R-BND-004
  Scenario: An agent with several backends starts on the one with the most room
    Given an agent whose entry lists two available backends where the second has more room
    When the agent is launched
    Then the seats file records the second backend for the seat

  @R-BND-004
  Scenario: A seat start is refused when the registry cannot be read
    Given a registry that cannot be read
    When an agent is launched without the over-allocation option
    Then the exit status is nonzero
    And the message names what failed and the over-allocation remedy
    And the seats file is unchanged

  @R-BND-005
  Scenario: The operator overrides an allocation and the override is recorded
    Given a backend with no room for the fleet
    When the operator launches an agent with the over-allocation option
    Then the seat starts
    And an "over_allocation" event is logged with the fleet, the agent, and the backend

  @R-BND-006
  Scenario: A seat with no entry is counted by its harness
    Given a live seat that no fleet names and one cloud entry that lists its harness
    When usage is read
    Then the seat counts against that cloud entry

  @R-BND-006
  Scenario: A seat with no matching entry is shown as unassigned
    Given a live seat whose harness no cloud entry lists
    When usage is read
    Then the seat is counted as "unassigned"

  @R-BND-006
  Scenario: A temporary seat belongs to its recorded fleet
    Given a seats file row with temp true recorded for fleet "alpha"
    When fleet "beta" scopes its seats
    Then the row is not in the scope of fleet "beta"
    And the row is in the scope of fleet "alpha"

  @R-BND-007
  Scenario: An unreadable working count is unknown, never zero
    Given a seat whose harness has no subagent reader
    When a wake builds its backend section
    Then the working count for that seat shows "unknown"

  @R-BND-007
  Scenario: An Ollama load reading is shown as models loaded
    Given a local backend with load type "ollama_ps" and 2 models loaded
    When usage is read
    Then the load reads "load unknown (2 models loaded)"

  @R-BND-008
  Scenario: A work-pending wake carries a backends section that starts with the working-agent line
    Given a fleet with ready work and one backend line
    When the wake is built for reason "work_pending"
    Then the wake has a "Backends:" section
    And its first line starts with "Working agents:"

  @R-BND-008
  Scenario: A full fleet holds the low-work wake
    Given a fleet whose every backend has no spare thread
    When the daemon checks the fleet with ready work and an idle captain
    Then "work_pending" is held and "work-pending: fleet full" is logged
    And no cooldown is consumed

  @R-BND-008
  Scenario: An over-limit backend line shows OVER LIMIT in place of spare
    Given a backend with a limit of 1 and 2 working agents
    When the wake is built
    Then the backend line shows "OVER LIMIT" and no spare value

  @R-BND-009
  Scenario: The usage command shows a cross-fleet capacity view
    Given a registry with two fleets that each hold a limit on backend "box"
    When the operator runs the registry tool "usage"
    Then the output shows lanes, working, and spare for "box"
    And the output shows limit, allocation, live, working, and spare for each fleet

  @R-BND-009
  Scenario: A duplicate add is refused naming set
    Given a registry with a backend "box"
    When the operator runs the registry tool "add" with the name "box"
    Then the exit status is nonzero
    And the message names "set"

  @R-BND-010
  Scenario: A caller that is not a quartermaster holder is refused
    Given a caller in a pane whose agent is not a quartermaster holder
    When the caller runs the registry tool "set" on a backend
    Then the exit status is nonzero
    And the message says registry changes belong to the quartermaster
    And the registry is unchanged

  @R-BND-010
  Scenario: The outside operator may change the registry
    Given a caller with no pane id
    When the caller runs the registry tool "set" on a backend notes value
    Then the registry holds the new notes

  @R-BND-010
  Scenario: Any caller may run a read command
    Given a caller in a pane whose agent is not a quartermaster holder
    When the caller runs the registry tool "list"
    Then the exit status is 0

  @R-BND-010
  Scenario: Add needs a ruling unless the operator calls
    Given a quartermaster caller in a pane
    When the caller runs the registry tool "add" with no ruling
    Then the exit status is nonzero

  @R-BND-011
  Scenario: A passed health check returns a suspect backend to available
    Given a backend with status "suspect" and 2 consecutive failures
    When the health check passes
    Then the backend status is "available"
    And the consecutive failures are 0

  @R-BND-011
  Scenario: A failed health check adds one failure and the backend stays suspect
    Given a backend with status "suspect" and 1 consecutive failure
    When the health check fails
    Then the backend status is "suspect"
    And the consecutive failures are 2

  @R-BND-011
  Scenario: A seat that replied in the last 300 seconds passes the check without a prompt
    Given a suspect backend and a seat on it that completed a reply 100 seconds ago
    When the monitor checks the backend
    Then the result is "passed"
    And no test prompt is sent

  @R-BND-011
  Scenario: A working seat makes the check skip, not fail
    Given a suspect backend and a working seat on it that has not replied recently
    When the monitor checks the backend
    Then a "backend_check" event is logged with result "skipped" and cause "seat_working"
    And the consecutive failures are unchanged

  @R-BND-011
  Scenario: Three real failures alert the quartermaster once
    Given a suspect backend with 2 consecutive failures
    When the third check fails
    Then the quartermaster is alerted once
    And the backend stays "suspect"

  @R-BND-011
  Scenario: A setter that is not allowed is refused
    Given a backend with status "available"
    When a quartermaster-holder caller that is neither the monitor nor a captain sets it to "suspect"
    Then the change is refused with "status_not_allowed"

  @R-BND-012
  Scenario: A load check reads the status endpoint and not the journal
    Given a local backend with a prometheus load path
    When the monitor reads the load
    Then only the endpoint plus the load path is requested
    And no system journal or service log is read

  @R-BND-013
  Scenario: A status change is written to the seats file and not to the registry
    Given a registry with a backend "box"
    When the quartermaster sets the status of "box" to "away" with a return time
    Then the seats file holds a backend_status entry for "box" with the setter and the time of change
    And the registry file is byte for byte unchanged

  @R-BND-013
  Scenario: A backend with no status entry reads as available
    Given a backend with no backend_status entry
    When its status is read
    Then the status is "available"

  @R-BND-010
  Scenario: A captain that is not a quartermaster holder may flag a backend suspect
    Given a fleet whose policy lists a quartermaster and a captain pane that is not a holder
    When the captain sets a registry backend to "suspect"
    Then the backend is suspect and its suspect_since is set

  @R-BND-010
  Scenario: A captain that is not a quartermaster holder may not set any other status
    Given a fleet whose policy lists a quartermaster and a captain pane that is not a holder
    When the captain sets a registry backend to "reserved"
    Then the change is refused with "backend registry changes belong to the quartermaster"
