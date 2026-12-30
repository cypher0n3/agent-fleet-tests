Feature: Monitor liveness and notifications
  As a fleet operator
  I want the monitor daemon to prove it is alive, route every alert by level, and gate notional seats
  So that a hung or dead daemon is restarted and reported and I hear urgent problems on the right channel

  @R-MON-023
  Scenario: The daemon reports readiness and keepalives to the service manager
    Given a monitor daemon started under a service manager that offers a notify socket
    When the daemon has loaded its policy and state
    Then the notify socket receives READY=1 and a first WATCHDOG=1 before any tick work
    And a WATCHDOG=1 follows every tick and every 30 seconds through a planned wait

  @R-MON-023
  Scenario: A tick that runs longer than 300 seconds ends the daemon with exit 1
    Given a monitor daemon whose one tick of work runs for more than 300 seconds
    When the stall guard checks the tick
    Then the daemon process ends with exit 1 so that the service manager restarts it

  @R-MON-023
  Scenario: A planned wait never counts as a stall
    Given a monitor daemon sleeping to its next tick for more than 300 seconds
    When the stall guard checks the daemon
    Then the daemon keeps running
    And a WATCHDOG=1 is sent every 30 seconds during the wait

  @R-MON-023
  Scenario: A restart after a failed run is logged to the system log
    Given the monitor state holds a previous run record with no clean_stop
    When the daemon starts
    Then the system log holds one daemon_restarted line naming the fleet and the previous run's start
    And the monitor state holds a new run record with its own id and started_at

  @R-MON-023
  Scenario: An orderly stop is not reported as a restart
    Given a daemon that stopped in an orderly way and set clean_stop on its run record
    When the daemon starts again
    Then the system log holds no daemon_restarted line

  @R-MON-023
  Scenario: Herdr unreachable for one outcome window alerts the operator once
    Given herdr is unreachable
    When one outcome window passes
    Then the system log holds the herdr_unreachable degraded condition
    And one emergency notification is sent for the episode

  @R-MON-023
  Scenario: Herdr running outside its unit is never notified
    Given herdr is running outside its service unit and is reachable
    When the daemon ticks
    Then no notification is sent about herdr

  @R-MON-023
  Scenario: The daemon never restarts or signals herdr
    Given herdr is unreachable
    When the daemon ticks
    Then the daemon does not restart, stop, start, or signal herdr

  @R-MON-024
  Scenario: An urgent problem sends a desktop notification with detail when a desktop is detected
    Given a desktop is detected with a notifier command and a session bus socket
    When an urgent problem is raised
    Then a desktop notification is sent with the title "<fleet>: <what happened>"
    And its body says what is wrong and what the operator can do

  @R-MON-024
  Scenario: An agent note sends a desktop notification
    Given a desktop is detected and a captain seat is live
    When the captain sends an urgent note with a title and a body
    Then a desktop notification shows that title and body

  @R-MON-024
  Scenario: No desktop leaves desktop notifications off with the reason shown
    Given no session bus socket exists
    When I run fleet-monitor status
    Then the output shows the notify mode is off with its reason

  @R-MON-025
  Scenario: A cloud seat that names no pool is denied by the notional gate
    Given a notional seat that is not on a local registry entry
    When I run notional-gate for the seat with a harness, a model, and an effort but no pool
    Then the decision is a denial and no seat is opened

  @R-MON-025
  Scenario: A denial for lack of a grant carries the grant command
    Given a money pool with no active grant
    When I run notional-gate for a seat on that pool
    Then the decision is a denial whose output carries grant_command

  @R-MON-025
  Scenario: A seat name that is not one word of printable characters is a usage error
    Given a declared pool
    When I run notional-gate with a seat name that holds a space
    Then the exit code is 2

  @R-MON-025
  Scenario: A seat inside quiet hours with no grant is denied
    Given a percent pool with an allowance and no grant
    And the time is inside the fleet-wide quiet hours
    When I run notional-gate for a seat on that pool
    Then the decision is a denial

  @R-MON-025
  Scenario: A seat whose model is not in the cheap models is denied
    Given a percent pool whose allowance lists cheap_models and a readable meter
    When I run notional-gate for a seat whose model and effort are not in cheap_models
    Then the decision is a denial and the reason names the model

  @R-MON-026
  Scenario: The setup guide renders the daemon unit for a fleet
    Given the unit templates of the agent-fleet skill
    When the renderer fills the daemon unit for a fleet
    Then the unit holds the fleet name and a watchdog of 300 seconds
    And no placeholder is left in the result

  @R-MON-026
  Scenario: The renderer refuses an unknown placeholder
    Given a unit template that holds an unknown placeholder
    When the renderer fills it
    Then the renderer refuses and the unit is not produced

  @R-MON-026
  Scenario: The setup guide renders the notify unit and links it with OnFailure
    Given the unit templates of the agent-fleet skill
    When the renderer fills the daemon unit and the notify unit for a fleet
    Then the daemon unit sets OnFailure to the notify unit of the same fleet

  @R-MON-026
  Scenario: The setup check only reports a missing job
    Given a host where the daemon unit is not installed
    When the setup check runs
    Then it reports the missing job
    And it installs nothing

  @R-MON-032
  Scenario: A note is held in quiet hours by default
    Given the notify.fire map lists no channel for quiet_hours
    And the time is inside quiet_hours
    When an urgent note is raised
    Then the note is held and not sent
    And the notify event result is skipped with cause window

  @R-MON-032
  Scenario: A held note is sent at the first tick whose window allows it
    Given an urgent note held in quiet_hours
    When the daemon ticks in a window whose notify.fire lists urgent_notes
    Then the held note is sent

  @R-MON-032
  Scenario: A blocked desktop notification is dropped and not held
    Given the notify.fire map lists no monitor_desktop channel for the current window
    When an urgent problem is raised
    Then no desktop notification is sent
    And no desktop notification is sent at a later tick

  @R-MON-032
  Scenario: A channel fires only in a window that notify.fire lists for it
    Given the notify.fire map lists fyi_notes for work_hours only
    When an FYI note is raised inside work_hours
    Then the note is sent
    When an FYI note is raised in the other window
    Then the note is not sent

  @R-MON-036
  Scenario: Anything that needs a user response goes to the decision log as a question
    Given a stuck input that needs the user
    When the daemon handles it
    Then the decision log holds one question for it

  @R-MON-036
  Scenario: A hung pane goes to the system log with an urgent notification
    Given a captain pane that is hung
    When the daemon handles the hung pane
    Then the system log holds the alert
    And an urgent notification is sent
    And the decision log gains no card

  @R-MON-036
  Scenario: An unparsable board goes to the system log with a captain wake
    Given a task board that cannot be parsed
    When the daemon ticks
    Then the system log holds the alert
    And the captain is woken

  @R-MON-036
  Scenario: Entering a degraded condition logs once and never per tick
    Given a degraded condition that holds for three ticks
    When the daemon ticks three times
    Then the system log holds one line entering the condition
    And a recovery line is logged when the condition ends

  @R-MON-038
  Scenario: Every alert has one of three levels
    Given the alert kinds the specification lists
    When each alert is raised
    Then each carries exactly one level of emergency, urgent, or fyi

  @R-MON-038
  Scenario: An emergency fires on the emergency channels in quiet hours
    Given the time is inside quiet_hours
    And notify.emergency holds monitor_desktop and push
    When an emergency is raised
    Then the desktop notification and the push command both fire

  @R-MON-038
  Scenario: An emergency ignores notify.fire
    Given notify.fire lists no channel for the current window
    When an emergency is raised
    Then the channels of notify.emergency still fire

  @R-MON-038
  Scenario: An empty notify.emergency turns emergency notifications off
    Given notify.emergency lists no channel
    When an emergency is raised
    Then no emergency notification is sent

  @R-MON-039
  Scenario Outline: Each listed condition is an emergency
    Given the condition <condition> is detected
    When the alert is raised
    Then its level is emergency

    Examples:
      | condition                         |
      | a budget breach                   |
      | the monitor daemon down           |
      | herdr unreachable for one window  |
      | state_file_unwritable             |
      | heartbeat_stale                   |

  @R-MON-040
  Scenario Outline: Each system error has the level the specification gives it
    Given the system error <error> is detected
    When the alert is raised
    Then its level is <level>

    Examples:
      | error                                      | level     |
      | notifier_failing                           | emergency |
      | notifier_missing                           | emergency |
      | policy_invalid_reload                      | urgent    |
      | profile_drift                              | urgent    |
      | a memory-pressure hold past 30 minutes     | urgent    |
      | old_format_file                            | fyi       |
      | a restarted daemon                         | fyi       |

  @R-MON-041
  Scenario: The quartermaster receives every emergency
    Given a quartermaster seat is live
    When an emergency is raised
    Then the quartermaster receives a note of level emergency

  @R-MON-041
  Scenario: The quartermaster receives an urgent host-health alert
    Given a quartermaster seat is live
    When a memory-pressure hold lasts past 30 minutes
    Then the quartermaster receives a note of level urgent

  @R-MON-042
  Scenario: notifier_missing is raised at daemon start when the command is not found
    Given the notification command is not installed
    When the daemon starts
    Then a degraded event for component notifier with condition notifier_missing is written

  @R-MON-042
  Scenario: notifier_failing is raised after two failed sends in a row
    Given the notifier command exits non-zero on every send
    When two notifications are sent in a row
    Then a degraded event for component notifier with condition notifier_failing is written once

  @R-MON-042
  Scenario: One failed send does not raise notifier_failing
    Given the notifier command exits non-zero once and then succeeds
    When two notifications are sent
    Then no notifier_failing event is written

  @R-MON-043
  Scenario: A crashed monitor is reported by systemd when it gives up restarting on Linux
    Given the fleet-monitor unit sets OnFailure to the fleet-monitor-down unit
    When systemd gives up restarting the daemon
    Then the notify unit sends the emergency notification
    And one daemon_down line is written to the system log

  @R-MON-043
  Scenario: A stale heartbeat on macOS is reported by the separate check
    Given a heartbeat older than two tick intervals in the monitor state
    When the fleet-monitor-check job runs
    Then the emergency notification is sent and one daemon_down line is written

  @R-MON-043
  Scenario: A fresh heartbeat on macOS sends nothing
    Given a heartbeat younger than two tick intervals in the monitor state
    When the fleet-monitor-check job runs
    Then no notification is sent

  @R-MON-043
  Scenario: The restarted daemon's first completed tick sends the cleared notice
    Given a daemon-down emergency is open
    When the restarted daemon completes its first tick
    Then the cleared notice for the daemon-down emergency is sent

  @R-MON-044
  Scenario: An emergency episode fires once at its start and once when it clears
    Given an emergency condition that holds for five ticks and then clears
    When the daemon ticks through the episode
    Then one emergency notification is sent at the start
    And one cleared notification is sent when it clears

  @R-MON-044
  Scenario: Emergencies have no rate limit
    Given two separate emergency episodes begin within one minute
    When both are raised
    Then both are sent

  @R-MON-045
  Scenario: Setup offers the push setups when no urgent_push is set
    Given a policy with no urgent_push
    When the agent follows the setup guide
    Then it offers the push setups of the skill reference
    And it helps the operator test one before writing it into the policy

  @R-MON-045
  Scenario: A push command that holds a secret is refused
    Given a push command that contains a token, a webhook URL, or a password
    When it is written into the policy
    Then the policy is refused

  @R-MON-046
  Scenario: The push command sees the alert level in its environment
    Given an urgent_push command that records its environment
    When an urgent alert and an emergency alert are raised
    Then the command ran with FLEET_ALERT_LEVEL urgent for the urgent alert
    And with FLEET_ALERT_LEVEL emergency for the emergency alert
