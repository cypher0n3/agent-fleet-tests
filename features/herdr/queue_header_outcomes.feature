Feature: Safe send queue, header, saved messages, and outcomes
  As a sender of messages to agent panes
  I want refused messages saved and delivered later, a standard header on every message, and one clear outcome per send
  So that no message is lost or sent twice and every result says what to do next

  @R-SEND-008
  Scenario: A send that failed after typing began is never resent
    Given a send whose typing began and then failed
    When the send ends
    Then the outcome is "uncertain"
    And the message is not sent a second time
    And the message is dead as possibly delivered

  @R-SEND-008
  Scenario: A repeated identical prompt within 60 seconds is not saved or sent twice
    Given a prompt to a target that was saved 10 seconds ago
    When I send the same prompt to the same target
    Then the report returns the existing message id
    And only one saved message exists for that prompt

  @R-SEND-008
  Scenario: The again switch sends a new copy
    Given a prompt to a target that was saved 10 seconds ago
    When I send the same prompt to the same target with the again switch
    Then a new message id is returned
    And two saved messages exist for that prompt

  @R-SEND-008
  Scenario: A repeat after the 60 second window is a new message
    Given a prompt to a target that was saved 61 seconds ago
    When I send the same prompt to the same target
    Then a new message id is returned

  @R-SEND-009
  Scenario: A refused send is saved and the wait ending returns queued
    Given a target whose box holds typed text
    When I send "hello" to the target and the wait of 0 seconds ends
    Then the outcome is "queued" with the exit code 0
    And the report holds "kept" as true and a message id
    And the message is saved in the waiting state

  @R-SEND-009
  Scenario: Saved messages for a pane are delivered oldest first
    Given a pane with two waiting saved messages, the older one first
    And the pane now shows an empty box
    When the background deliverer runs
    Then the older message is sent before the newer one

  @R-SEND-009
  Scenario: The no-handoff switch returns the refusal without starting a deliverer
    Given a target whose box holds typed text
    When I send "hello" to the target with the no-handoff switch
    Then the outcome is "refused_retryable"
    And no deliverer is started

  @R-SEND-009
  Scenario: A refusal that never queues is not saved
    Given a target that does not exist
    When I send "hello" to the target
    Then the outcome is "target_missing"
    And no message is saved

  @R-SEND-010
  Scenario: A sender name from the closed set of forms is accepted
    Given a caller whose name is derived as "build-1"
    When I send "hello" to a valid target
    Then the header names the sender "build-1"

  @R-SEND-010
  Scenario: The reserved sender operator is refused
    Given a caller named "operator"
    When I send "hello" to a valid target
    Then the outcome is "usage_error" with the reason "reserved_sender"
    And nothing is sent

  @R-SEND-010
  Scenario: A name beginning with operator is refused ignoring case
    Given a caller named "Operator-2"
    When I send "hello" to a valid target
    Then the outcome is "usage_error" with the reason "reserved_sender"

  @R-SEND-010
  Scenario: The monitor name is accepted only outside a pane
    Given a caller named "fleet-monitor" that runs inside a pane
    When I send "hello" to a valid target
    Then the outcome is "usage_error" with the reason "reserved_sender"

  @R-SEND-010
  Scenario: The monitor name is accepted from a service outside any pane
    Given a caller named "fleet-monitor" that runs outside any pane
    When I send "hello" to a valid target
    Then the send is not refused for its sender

  @R-SEND-010
  Scenario: A caller pane with no name fails
    Given a caller pane that has no name from any source
    When I send "hello" to a valid target
    Then the error is "caller_unnamed" with the exit code 2
    And the report names the variable "AGENT_FLEET_AGENT" to set
    And the report gives the second remedy of renaming the pane with herdr

  @R-SEND-011
  Scenario: Every message carries the standard header
    Given a caller named "build-1" in the fleet "alpha" with the role "lead" in the pane "p1"
    When I send "hello" to an empty target
    Then the text typed starts with "[agent build-1@alpha (lead)@p1, not operator]"

  @R-SEND-011
  Scenario: The reply switch adds reply wanted before the bracket
    Given a caller named "build-1" in the fleet "alpha" with the role "lead" in the pane "p1"
    When I send "hello" to an empty target with the reply switch
    Then the text typed starts with "[agent build-1@alpha (lead)@p1, not operator, reply wanted]"

  @R-SEND-011
  Scenario: A caller outside any pane shows ext as its pane
    Given a service caller named "build-1" in the fleet "alpha" with the role "lead" and no pane id
    When I send "hello" to an empty target
    Then the text typed starts with "[agent build-1@alpha (lead)@ext, not operator]"

  @R-SEND-011
  Scenario: One slash command may be sent without the header
    Given an empty target
    When I send "/compact" to the target with the no-header switch
    Then the text typed is exactly "/compact"

  @R-SEND-011
  Scenario: Input that is not one slash command is sent with the header instead
    Given an empty target
    When I send "please do this" to the target with the no-header switch
    Then the text typed starts with the standard header
    And the report carries a normalized note

  @R-SEND-011
  Scenario: A goal send implies no header and keeps its line breaks
    Given an empty target
    When I send a two-line goal text to the target with the goal switch
    Then the text typed carries no header
    And the line breaks of the text are kept

  @R-SEND-011
  Scenario: A later line that looks like a header is delivered through the inbox
    Given an empty target and a recipient whose home is verified
    When I send a message whose second line starts with "[agent"
    Then the message is delivered as a file in the recipient's inbox
    And the report carries a normalized note naming "header_lookalike"

  @R-SEND-011
  Scenario: A lookalike line is refused when the inbox route cannot be used
    Given an empty target and a recipient whose home cannot be verified
    And a message whose second line starts with "[agent" and cannot be folded away
    When I send the message to the target
    Then the outcome is "usage_error" with the reason "header_lookalike"
    And the report names the line number of the offending line
    And nothing is sent

  @R-SEND-012
  Scenario: A long message is delivered as a file in the inbox of the recipient's verified home
    Given an empty target and a recipient whose home is verified
    When I send a message of 2500 characters to the target
    Then a file with the message text is written in that home's inbox
    And the text typed is a pointer that starts with "REPORT:"

  @R-SEND-012
  Scenario: The inbox home is never derived from the sender's workspace
    Given a sender whose workspace differs from the recipient's verified home
    When I send a message of 2500 characters to the recipient
    Then the file is written under the recipient's verified home
    And nothing is written under the sender's workspace

  @R-SEND-012
  Scenario: A long message is split into ordered parts when the home cannot be verified
    Given an empty target and a recipient whose home cannot be verified
    When I send a message of 4500 characters to the target
    Then the message is sent as parts of at most 2000 characters each
    And each part is labelled "(part 1 of 3)" and so on in order
    And the parts go to the same target through the saved-message queue
    And the report carries a "split_message" note naming the count

  @R-SEND-012
  Scenario: A repeated long message within 60 seconds reuses the earlier file
    Given a long message delivered to a recipient 10 seconds ago
    When I send the same long message from the same sender to the same recipient
    Then no new file is written
    And the earlier saved message is reused

  @R-SEND-012
  Scenario: Nothing is sent when the target cannot be resolved
    Given a target that cannot be resolved
    When I send a message of 2500 characters to the target
    Then nothing is sent
    And no file is written

  @R-SEND-012
  Scenario: A dry run reports the would-be path or part count
    Given an empty target and a recipient whose home is verified
    When I send a message of 2500 characters to the target as a dry run
    Then the report names the path the file would have
    And nothing is written and nothing is sent

  @R-SEND-013
  Scenario: Every send ends in one outcome with the standard fields
    Given an empty target
    When I send "hello" to the target
    Then the report holds "outcome", "reason", "retryable", "stop", and "exit_code"

  @R-SEND-013
  Scenario: A retryable refusal exits 10
    Given a target whose box holds typed text
    When I send "hello" to the target with the no-handoff switch
    Then the exit code is 10
    And the report says the call is retryable

  @R-SEND-013
  Scenario: A blocked target exits 14
    Given a blocked target
    When I send "hello" to the target with the no-handoff switch
    Then the exit code is 14

  @R-SEND-013
  Scenario: A wrong command line exits 2
    Given an empty target
    When I send "hello" with a switch the tool does not know
    Then the exit code is 2

  @R-SEND-013
  Scenario: A caller outside herdr exits 1 and stops
    Given a caller that runs outside herdr
    When I send "hello" to a target
    Then the outcome is "not_in_herdr"
    And the exit code is 1
    And the report says the same call never can succeed

  @R-SEND-013
  Scenario: A refusal for bad input is retryable with a remedy even when it stops
    Given an empty target
    When I send the text of a file that cannot be read to the target
    Then the outcome is "invalid_input" with the reason "unreadable_file"
    And the report says "stop" is true and "retryable" is true
    And the report gives a remedy

  @R-SEND-013
  Scenario: A missing profile is refused permanently
    Given a target with no profile and no kind given
    When I send "hello" to the target
    Then the outcome is "refused_permanent" with the reason "no_profile"
    And the report says "stop" is true

  @R-SEND-013
  Scenario: An own-pane target is invalid
    Given a caller that targets its own pane
    When I send "hello" to the target
    Then the outcome is "target_invalid" with the reason "own_pane"

  @R-SEND-014
  Scenario: A dead message is not a target error
    Given a saved message that died as "expired"
    When I send a new prompt to the same target
    Then the outcome is not "target_error"
    And the report names the dead message once
    And the report gives the dead reason "expired"

  @R-SEND-014
  Scenario: A dead message says whether delivery was attempted
    Given a saved message that died as "interrupted_during_send"
    And a saved message that died as "expired"
    When I send a new prompt to the same target
    Then the report says the first message may have been delivered
    And the report says the second message was never sent

  @R-SEND-014
  Scenario: A dead message is reported only once
    Given a saved message that died and was reported to a prompt
    When I send another prompt to the same target
    Then the dead message is not reported again

  @R-SEND-015
  Scenario: A new saved message is waiting
    Given a target whose box holds typed text
    When I send "hello" to the target and the wait ends
    Then the stored state of the message is "waiting"

  @R-SEND-015
  Scenario: A claimed message that is sent becomes sent
    Given a waiting saved message and an empty target box
    When the message is claimed and the send succeeds
    Then the stored state is "sent"

  @R-SEND-015
  Scenario: A claim that fails after typing becomes dead as possibly delivered
    Given a waiting saved message that is claimed
    When the send fails after typing began
    Then the stored state is "dead_possibly_delivered" with the reason "send_failed"

  @R-SEND-015
  Scenario: A claim older than 60 seconds is retired
    Given a saved message claimed 61 seconds ago
    When the next sweep runs
    Then the stored state is "dead_possibly_delivered" with the reason "interrupted_during_send"

  @R-SEND-015
  Scenario: A waiting message that expires is dead unsent
    Given a waiting saved message past its expiry
    When the deliverer attempts it and is still refused
    Then the stored state is "dead_unsent" with the reason "expired"

  @R-SEND-015
  Scenario: A waiting message to a pane herdr no longer lists is dead unsent
    Given a waiting saved message for a pane that herdr no longer lists
    When the deliverer attempts it
    Then the stored state is "dead_unsent" with the reason "target_gone"

  @R-SEND-015
  Scenario: A dropped message is never sent
    Given a waiting saved message
    When I drop the message
    Then the stored state is "dropped"
    And the deliverer never sends it

  @R-SEND-015
  Scenario: A reason that does not belong to the state is refused
    Given a saved message in the waiting state
    When a change sets the state "dead_unsent" with the reason "send_failed"
    Then the change is refused
    And the stored record is unchanged

  @R-SEND-015
  Scenario: Old finished records are swept
    Given a sent message ended 3601 seconds ago
    And a dead message ended 8 days ago
    When I list pending messages
    Then neither record is listed
    And both are removed from the store

  @R-SEND-015
  Scenario: A stored line that fails its schema is reported with its line number
    Given a store file with a bad record on line 3
    When I list pending messages
    Then the report names line 3
    And the line is not silently dropped

  @R-SEND-015
  Scenario: Message ids count in lowercase hex pairs and widen after ff
    Given a store whose counter holds ff
    When I save a message
    Then the message id is "M-0100"

  @R-SEND-015
  Scenario: The first message id is 01
    Given an empty store
    When I save a message
    Then the message id is "M-01"

  @R-SEND-016
  Scenario: The caller check prevents a mistake
    Given a caller that targets its own pane
    When I send "hello" to the target
    Then the send is refused with the reason "own_pane"

  @R-SEND-016
  Scenario: The pending commands do not require the caller to be inside herdr
    Given a caller that runs outside herdr
    When I list pending messages
    Then the report lists the saved messages
    And the exit code is 0

  @R-SEND-016
  Scenario: The sender is derived and has no switch
    Given the help text of the send tool
    When I look for a switch that sets the sender
    Then there is no sender switch, no role switch, and no external-caller switch

  @R-SEND-016
  Scenario: A synonym switch is accepted
    Given an empty target
    When I send "hello" to the target with the switch "--profile" in place of "--kind"
    Then the send uses the same kind as with "--kind"

  @R-SEND-016
  Scenario: A dash reads the message from standard input
    Given an empty target
    When I send "-" with the text "hello" on standard input
    Then the text typed includes "hello"

  @R-SEND-017
  Scenario: A saved sender is stored as a name
    Given a caller named "build-1" in the fleet "alpha"
    When the caller's message is saved
    Then the stored sender is the name "build-1@alpha"

  @R-SEND-017
  Scenario: The deliverer runs as a detached background process
    Given a saved message that was handed off
    When the prompt command returns
    Then a deliverer keeps running for the pane after the command exits
    And the report shows the deliverer as "started"

  @R-SEND-017
  Scenario: A second deliverer for the same pane is not started
    Given a deliverer that holds the lock for a pane
    When another message is handed off for that pane
    Then the report shows the deliverer as "running"
    And no second deliverer is started

  @R-SEND-017
  Scenario: A deliverer that cannot start leaves the message saved
    Given a deliverer that cannot be started
    When a message is handed off
    Then the report carries "handoff_error"
    And the message stays saved

  @R-SEND-017
  Scenario: The deliverer exits when nothing waits
    Given a deliverer for a pane with no waiting message
    When it finishes its pass
    Then it exits

  @R-SEND-018
  Scenario: A workspace label is matched ignoring case
    Given a herdr workspace whose label is "Alpha"
    When I send "hello" to "build-1@alpha"
    Then the target resolves to the agent named "build-1" in that workspace

  @R-SEND-018
  Scenario: A workspace row carries label and not name
    Given a captured herdr workspace row that holds "label" and no "name"
    When the caller's fleet is resolved
    Then the fleet is the row's label

  @R-SEND-018
  Scenario: A target in an unknown fleet is not resolved
    Given no herdr workspace labelled "nowhere"
    When I send "hello" to "build-1@nowhere"
    Then the outcome is "target_missing"
    And nothing is typed into any pane

  @R-SEND-020
  Scenario: A repeated frame refusal on an idle pane raises a profile drift warning
    Given a pane that herdr reports idle
    And the refusal "no_input_frame" has repeated for the profile drift time
    When the deliverer attempts a saved message for the pane
    Then a "profile_drift" condition is recorded once for the pane
    And it names the kind and the refusal

  @R-SEND-020
  Scenario: A repeated chrome refusal on an idle pane raises a profile drift warning
    Given a pane that herdr reports idle
    And the refusal "unrecognized_chrome" has repeated for the profile drift time
    When the deliverer attempts a saved message for the pane
    Then a "profile_drift" condition is recorded for the pane

  @R-SEND-020
  Scenario: A refusal shorter than the drift time raises no warning
    Given a pane that herdr reports idle
    And the refusal "no_input_frame" has repeated for less than the profile drift time
    When the deliverer attempts a saved message for the pane
    Then no "profile_drift" condition is recorded

  @R-SEND-020
  Scenario: A refusal on a pane that is not idle raises no warning
    Given a pane that herdr reports working
    And the refusal "no_input_frame" has repeated for the profile drift time
    When the deliverer attempts a saved message for the pane
    Then no "profile_drift" condition is recorded

  @R-SEND-020
  Scenario: The captain or operator is notified before the message expires
    Given a "profile_drift" condition recorded by the deliverer for a pane
    When the monitor runs before the saved message for the pane expires
    Then a notification for the captain or operator is recorded for the pane

  @R-SEND-020
  Scenario: A later successful send clears the warning
    Given a recorded "profile_drift" condition for a pane
    When a later send to the pane succeeds
    Then the "profile_drift" condition is cleared

  @R-SEND-022
  Scenario: Output is one JSON line by default
    Given an empty target
    When I send "hello" to the target
    Then the output is exactly one line
    And the line is one JSON object

  @R-SEND-022
  Scenario: The yaml switch prints the same record as one YAML document
    Given an empty target
    When I send "hello" to the target with the yaml switch
    Then the output is one YAML document
    And it holds the same record as the JSON line

  @R-SEND-022
  Scenario: The json switch is accepted and changes nothing
    Given an empty target
    When I send "hello" to the target with the json switch
    Then the output is the same one JSON line as without the switch

  @R-SEND-024
  Scenario: A slash command is sent on its own
    Given an empty target
    When I send the one slash command "/model fast" to the target with no header
    Then the pane receives exactly "/model fast"

  @R-SEND-024
  Scenario: Two slash commands are two separate sends
    Given an empty target
    When I send "/model fast" with no header and then send "/effort high" with no header
    Then the pane receives two separate sends, "/model fast" and then "/effort high"
    And neither send carries the other command

  @R-SEND-025
  Scenario: A name is found among the seats of every listed workspace
    Given a fleet listing the workspaces "alpha" and "beta" and a seat "scribe" in "beta"
    When I send "hello" to "scribe"
    Then the message goes to the seat in "beta"

  @R-SEND-027
  Scenario: A bare lane name is refused before any herdr call
    Given a lane "+crew" with peers and a fake herdr that records its calls
    When I send "hello" to "crew"
    Then the send is refused as a lane address
    And the fake herdr received no call

  @R-SEND-011
  @R-SEND-032
  Scenario: The no-header switch also takes one shell command line
    Given an empty target of the kind "xorc"
    When I send "!!ls" to the target with the no-header switch
    Then the text pasted is exactly "!!ls"
    And the report carries no normalized note

  @R-SEND-032
  Scenario: A shell line for a kind with no shell prefix is sent with the header
    Given an empty target of a kind with no shell prefix
    When I send "!ls" to the target with the no-header switch
    Then the text typed starts with the standard header
    And the report carries a normalized note

  @R-SEND-032
  Scenario: Two shell lines are not one shell command
    Given an empty target of the kind "xorc"
    When I send a two-line text whose first line starts with "!" to the target with the no-header switch
    Then the text pasted starts with the standard header

  @R-SEND-033
  Scenario: The shell switch adds the prefix when it is missing
    Given an empty target of the kind "xorc"
    When I send the shell command "ls" to the target with the shell switch
    Then the text pasted is "!ls" with no header

  @R-SEND-033
  Scenario: The shell switch keeps a prefix that is present
    Given an empty target of the kind "xorc"
    When I send the shell command "!!ls" to the target with the shell switch
    Then the text pasted is exactly "!!ls"

  @R-SEND-033
  Scenario: The shell switch is refused for a kind with no shell prefix
    Given an empty target of a kind with no shell prefix
    When I send the shell command "ls" to the target with the shell switch
    Then the outcome is "usage_error" with the reason "shell_not_supported"
    And nothing is sent

  @R-SEND-033
  Scenario: The shell switch refuses more than one line
    Given an empty target of the kind "xorc"
    When I send a two-line shell command to the target with the shell switch
    Then the outcome is "usage_error" with the reason "shell_not_one_line"
    And nothing is sent

  @R-SEND-034
  Scenario: A shell send is reported as a host shell command outside the sandbox
    Given an empty target of the kind "xorc"
    When I send the shell command "ls" to the target with the shell switch
    Then the report carries a note "host_shell_command"
    And the note says the command runs on the host outside the agent's sandbox

  @R-SEND-035
  Scenario: A normal send never starts with a slash or a shell prefix
    Given an empty target of the kind "xorc"
    When I send "!ls" and then "/model fast" to the target with the standard header
    Then each text sent starts with the standard header

  @R-SEND-033
  Scenario: A shell send is refused when the box does not start with the shell sign
    Given an empty target of the kind "xorc" whose box shows the sign ">" after the shell command is pasted
    When I send the shell command "ls" to the target with the shell switch
    Then no Enter is pressed
    And the outcome is "not_sent" with the reason "readback_mismatch"

  @R-SEND-028
  Scenario: A normal send is not submitted when the box shows a shell sign
    Given an empty target of the kind "xorc" whose box shows the sign "!" after a normal text is pasted
    When I send "hello" to the target
    Then no Enter is pressed
    And the outcome is "not_sent" with the reason "readback_mismatch"

  @R-SEND-011
  Scenario: A goal text that is a shell command is refused
    Given an empty target of the kind "xorc"
    When I send the text "!ls" to the target with the goal switch
    Then the outcome is "usage_error" with the reason "no_header_not_slash_command"
    And nothing is sent
