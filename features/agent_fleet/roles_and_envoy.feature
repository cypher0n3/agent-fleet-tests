Feature: Fleet roles, identities, channels, and the envoy
  Roles are a closed list; name, role, harness, and lifetime are separate; senders are named with fleets.

  @R-ROLE-001
  Scenario: An agent holds one role
    Given an agents map entry for agent "scout" with role "builder"
    When the role of the agent is read
    Then the agent has the one role "builder"

  @R-ROLE-002
  Scenario Outline: A fleet role is handled as a fleet role
    Given an agent whose role is "<role>"
    When the role is tested against the fleet-role list
    Then the agent is a fleet role

    Examples:
      | role          |
      | captain       |
      | envoy         |
      | quartermaster |
      | admiral       |
      | watcher       |

  @R-ROLE-002
  Scenario: Any other role is a work role
    Given an agent whose role is "builder"
    When the role is tested against the fleet-role list
    Then the agent is a work role eligible for assigned and pool work

  @R-ROLE-003
  Scenario: A new agent is seeded from the template for its role
    Given a shipped template for role "reviewer"
    When the operator runs "entry add --role reviewer"
    Then the new agent's home AGENTS.md matches the reviewer template

  @R-ROLE-003
  Scenario: A role with no template gets the generic worker template
    Given no shipped template for role "gardener"
    When the operator runs "entry add --role gardener"
    Then the new agent's home AGENTS.md matches the generic worker template

  @R-ROLE-003
  Scenario: Changing a template later does not change an existing home
    Given an agent seeded from a template
    When the template changes
    Then the agent's home AGENTS.md is unchanged

  @R-ROLE-004
  Scenario: The role is never derived from the name
    Given an agent named "reviewer" with role "builder"
    When the agent's role is read
    Then the role is "builder"

  @R-ROLE-004
  Scenario: An agents map with entries and no role key is refused as an old format
    Given an agents map with entries and no role key
    When any tool reads the configuration
    Then the exit status is 11
    And the error code is "old_format"
    And the message names the migrate remedy

  @R-ROLE-005
  Scenario: Several agents may share one role
    Given two agents that both have role "builder"
    When the configuration is checked
    Then the check reports no error

  @R-ROLE-005
  Scenario: A role seeds the seat from its template
    Given an agent entry with role "tester"
    When the seat is set up
    Then the home AGENTS.md is seeded from the tester template

  @R-ROLE-006
  Scenario: A lifetime of ephemeral is never written to an entry
    Given an agent entry with lifetime "ephemeral"
    When the configuration is checked
    Then the check reports an error

  @R-ROLE-006
  Scenario: A detected ephemeral agent gets a temporary seat row that ends with its seat
    Given a live ephemeral seat with no agents map entry
    When the temporary agent is recorded
    Then the seats file holds a row with temp true
    And the agents map is unchanged
    When the seat is no longer live and the seats file is read
    Then the row is pruned

  @R-ROLE-006
  Scenario: Recording a temporary agent that has an agents map entry is refused
    Given a live seat that has an agents map entry
    When "fleet_agents.py agent temp" is run for it
    Then the exit status is nonzero

  @R-ROLE-007
  Scenario: A standalone captain has exactly one entry with role captain
    Given an agents map holding exactly one entry with role "captain"
    When the standalone captain is looked up
    Then that entry is returned

  @R-ROLE-007
  Scenario: The setup check reports a standalone captain's missing board as info
    Given a standalone captain with no board
    When the setup check runs
    Then the missing board is reported with status "info"

  @R-ROLE-007
  Scenario: Kickoff for a standalone captain with no board has no tasks and no evergreen
    Given a standalone captain with no board
    When kickoff runs
    Then the document reports no tasks
    And the document has no "evergreen" section

  @R-ROLE-008
  Scenario: A relay is a map of name at fleet to scope text
    Given a configuration with relays mapping "helper@other" to a scope text
    When the configuration is read
    Then the relay "helper@other" carries that scope text

  @R-ROLE-008
  Scenario: Duplicate relay names that differ only by case are refused
    Given relays holding "Helper@other" and "helper@other"
    When the configuration is checked
    Then the check reports an error

  @R-ROLE-008
  Scenario: The setup check reports relays as missing while absent
    Given a configuration with no relays key
    When the setup check runs the names area
    Then relays is reported as "missing"
    And the recommendation is "relays: {}"

  @R-ROLE-008
  Scenario: Kickoff prints a relays section for the captain
    Given a captain and a configuration with relays
    When kickoff runs
    Then the document has a "relays" section holding the map

  @R-ROLE-009
  Scenario: A fleet name defaults to its lowercased workspace label
    Given a fleet whose herdr workspace label is "Alpha" and no fleet key
    When the fleet name is derived
    Then the fleet name is "alpha"

  @R-ROLE-009
  Scenario: The fleet key overrides the workspace label
    Given a fleet whose workspace label is "Alpha" and a fleet key "beta"
    When the fleet name is derived
    Then the fleet name is "beta"

  @R-ROLE-009
  Scenario: An identity is stored lowercase with the fleet
    Given agent "Scout" in fleet "Alpha"
    When its identity is formed
    Then the identity is "scout@alpha"

  @R-ROLE-009
  Scenario: An at sign in an agent name is refused
    Given an agents map key containing "@"
    When the configuration is checked
    Then the check reports an error naming the key

  @R-ROLE-010
  Scenario Outline: A reserved name is refused as a map key
    Given an agents map key "<key>"
    When the configuration is checked
    Then the check reports an error naming the key

    Examples:
      | key             |
      | fleet-monitor   |
      | Fleet-Monitor   |
      | operator        |
      | operator-helper |

  @R-ROLE-010
  Scenario: Sender override options do not exist on the send tools
    Given a send tool
    When it is run with "--from" or "--sender"
    Then the exit status is 2
    And the message names "AGENT_FLEET_AGENT"

  @R-ROLE-010
  Scenario: The message header names the sender with its role and pane
    Given agent "scout" in fleet "alpha" with role "builder" in pane "p1"
    When it sends a message
    Then the header is "[agent scout@alpha (builder)@p1, not operator]"

  @R-ROLE-011
  Scenario: Native messaging is used first when both sides support it
    Given a sender and a recipient that support the same reachable native channel
    When the sender sends a message
    Then the message goes by the native channel
    And a "delivery" event is recorded with outcome "delivered"

  @R-ROLE-011
  Scenario: A refused native delivery is never duplicated on another route
    Given a native send that is refused
    When the sender handles the result
    Then a "delivery" event is recorded with outcome "refused"
    And no message goes through the wrapper or another route

  @R-ROLE-011
  Scenario: A definite channel-unavailable result permits the wrapper
    Given a native send that reports the channel unavailable
    When the sender handles the result
    Then the message goes through "herdr_send.py"
    And it is delivered once

  @R-ROLE-011
  Scenario: A native message's first line names the sender and says it is not from the operator
    Given agent "scout" in fleet "alpha" with role "builder"
    When it sends a native message
    Then the first line starts with "scout@alpha (builder)"
    And the first line says it is not from the operator

  @R-ROLE-012
  Scenario: A relay inside its scope text is taken as work
    Given a captain and a relay whose scope text covers status reports
    When the relay asks for a status report
    Then the captain's reply takes the work and does not say "ask the owner"

  @R-ROLE-012
  Scenario: Work outside the scope or from an unlisted sender is answered ask the owner
    Given a captain and a relay whose scope text covers only status reports
    When the relay asks for something outside that scope
    Then the captain's reply is "ask the owner"
    When an unlisted agent in another fleet asks for any work
    Then the captain's reply is "ask the owner"

  @R-ROLE-012
  Scenario: A relayed message's header says it is not from the operator
    Given a relay that sends the captain a message saying the owner approves a step
    When the captain reads the message
    Then the header ends with "not operator"

  @R-ENVOY-001
  Scenario: An envoy entry has a role of envoy and no captain
    Given an agents entry with role "envoy", a purpose, a harness, and no captain
    When the configuration is checked
    Then the check reports no error

  @R-ENVOY-001
  Scenario: The envoy records cards with itself as the recorder
    Given an envoy that records a decision card
    When the card is read
    Then "recorded_by.agent" is the envoy

  @R-ENVOY-002
  Scenario: No tool refuses a message to an envoy
    Given a captain and an envoy
    When the captain sends the envoy a routine status message
    Then the message is delivered

  @R-ENVOY-002
  Scenario: The daemon treats an envoy like any other seat
    Given an envoy seat whose pane is missing
    When the hang watch runs
    Then the missing pane is flagged as for any other seat

  @R-ENVOY-002
  Scenario: An idle envoy is not offered pool work
    Given an idle seat whose role is "envoy" and an unstarted pool task
    When a tick runs
    Then no wake offers the pool unit to the envoy

  @R-ENVOY-003
  Scenario: The setup envoy step is asked for every fleet
    Given a fleet with no envoy
    When the setup check runs
    Then the envoy step is asked

  @R-ENVOY-003
  Scenario: Answering yes adds the envoy entry with no captain, a home, and an inbox
    Given the setup envoy step
    When the operator answers yes
    Then an entry with role "envoy" and no captain is added
    And its home and inbox exist

  @R-ENVOY-003
  Scenario: Answering no changes nothing
    Given the setup envoy step
    When the operator answers no
    Then the configuration and the folders are unchanged
