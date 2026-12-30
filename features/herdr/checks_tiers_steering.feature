Feature: Safe send checks, tiers, post-send check, and steering
  As a sender of messages to agent panes
  I want a send to type only into a provably empty input box
  So that no unsubmitted text is overwritten and every send says how it was delivered

  @R-SEND-001
  Scenario: A send refuses a box that holds unsubmitted text
    Given an idle target whose input box holds the typed text "half a draft"
    When I send "hello" to the target
    Then the send is refused with the reason "typed_text"
    And nothing is typed into the pane
    And the box still holds "half a draft"

  @R-SEND-001
  Scenario: A send refuses when the input box cannot be verified
    Given an idle target whose screen shows no input frame
    When I send "hello" to the target
    Then the send is refused with the reason "no_input_frame"
    And nothing is typed into the pane

  @R-SEND-001
  Scenario: A send refuses a target that changes state during the checks
    Given an idle target that becomes blocked while the checks run
    When I send "hello" to the target
    Then the send is refused with the reason "state_changed"
    And nothing is typed into the pane

  @R-SEND-001
  Scenario: A send refuses a target that runs another kind than the one expected
    Given an idle target that runs the kind "codex"
    When I send "hello" to the target with the expected kind "claude"
    Then the send is refused with the reason "wrong_kind"
    And nothing is typed into the pane

  @R-SEND-002
  Scenario: Input-frame chrome is matched by shape and not by wording
    Given an idle target whose status bar uses wording the profile has never seen
    And the status bar has the shape of a known footer block below a blank line
    When I check the target
    Then the input box reads as empty

  @R-SEND-002
  Scenario: Unknown chrome directly below the prompt row is refused as typed text
    Given an idle target whose empty prompt row is directly followed by an unknown line
    When I send "hello" to the target
    Then the send is refused with the reason "typed_text"
    And nothing is typed into the pane

  @R-SEND-002
  Scenario: Unknown chrome after a blank line is refused as unrecognized chrome
    Given an idle target whose empty prompt row is followed by a blank line and an unknown line
    When I send "hello" to the target
    Then the send is refused with the reason "unrecognized_chrome"
    And nothing is typed into the pane

  @R-SEND-003
  Scenario: A top rule much narrower than the bottom rule is refused
    Given an idle target whose top rule is 6 columns narrower than its bottom rule
    When I send "hello" to the target
    Then the send is refused with the reason "no_input_frame"

  @R-SEND-003
  Scenario: A top rule at most 5 columns narrower than the bottom rule is accepted
    Given an idle target whose top rule is 5 columns narrower than its bottom rule
    And its box holds exactly the empty prompt row
    When I check the target
    Then the input box reads as empty

  @R-SEND-003
  Scenario: A box with more than one line is not empty
    Given an idle target whose framed box holds the prompt row and a second line
    When I send "hello" to the target
    Then the send is refused
    And nothing is typed into the pane

  @R-SEND-003
  Scenario: A placeholder is matched exactly
    Given an idle target whose prompt row shows the profile's placeholder text exactly
    And a second idle target whose prompt row shows the placeholder text with one word changed
    When I check both targets
    Then the first input box reads as empty
    And the second input box is refused as typed text

  @R-SEND-004
  Scenario: Every profile is pinned by a captured fixture
    Given the table of kind profiles
    When I list the captured fixtures
    Then each profile has a fixture captured from the real agent

  @R-SEND-004
  Scenario: The pasted-rule gap is documented
    Given a profile that names no signal a draft cannot fake
    When I read the skill documentation
    Then the documentation says a rule pasted within 5 columns of the pane width still passes as the top rule

  @R-SEND-005
  Scenario: The first tier delivers through the detected profile
    Given an idle target with a known profile and an empty box
    When I send "hello" to the target
    Then the report says the send used tier 1
    And the outcome is "sent"

  @R-SEND-005
  Scenario: The second tier is tried only after the first refused for a profile reason
    Given an idle target whose detected profile refuses with "no_profile"
    When I send "hello" to the target with the kind "claude"
    Then the report says the send used tier 2
    And the outcome is "sent"

  @R-SEND-005
  Scenario: A refusal for typed text never reaches a later tier
    Given an idle target whose input box holds the typed text "half a draft"
    When I send "hello" to the target with the kind "claude" and the raw fallback
    Then the send is refused with the reason "typed_text"
    And nothing is typed into the pane

  @R-SEND-005
  Scenario: The third tier is used only when the caller opts in
    Given an idle target addressed by its exact pane id whose profile is missing
    When I send "hello" to the target with the kind "claude" and the raw fallback
    Then the report says the send used tier 3
    And the report names the refusal that allowed tier 3 as "raw_fallback_reason"
    And the report shows the input as "unverified"

  @R-SEND-005
  Scenario: The third tier is not tried without the caller's opt-in
    Given an idle target addressed by its exact pane id whose profile is missing
    When I send "hello" to the target with the kind "claude" and no raw fallback
    Then nothing is typed into the pane without a proven empty box
    And the report holds no "raw_fallback_reason"
    And the report does not show the input as "unverified"

  @R-SEND-005
  Scenario: The third tier still refuses a target that is working
    Given a working target addressed by its exact pane id whose profile is missing
    When I send "hello" to the target with the kind "claude" and the raw fallback
    Then the send is refused
    And nothing is typed into the pane

  @R-SEND-006
  Scenario: A working target is steered by the method its profile names
    Given a working target whose profile names the steering method "enter"
    When I send "hello" to the target
    Then the report holds a steer record with the method "enter"

  @R-SEND-006
  Scenario: Every report says how the send steered
    Given an idle target with an empty box
    When I send "hello" to the target
    Then the report holds a steer record
    And the steer result is "not_applicable"

  @R-SEND-006
  Scenario: A working target is refused when working sends are disabled
    Given a working target
    When I send "hello" to the target with working sends disabled
    Then the send is refused with the reason "working"

  @R-SEND-007
  Scenario: The second Enter is pressed once when the queued message shows without a steering mark
    Given a working target whose profile names the steering method "enter_then_enter"
    And the box reads empty after the send
    And the queued message shows without a steering mark
    When I send "hello" to the target
    Then a second Enter is pressed exactly once
    And the steer result is "steered"

  @R-SEND-007
  Scenario: The second Enter is not pressed when the queued message already shows a steering mark
    Given a working target whose profile names the steering method "enter_then_enter"
    And the queued message shows a steering mark
    When I send "hello" to the target
    Then no second Enter is pressed
    And the steer result is "already_steering"

  @R-SEND-007
  Scenario: The second Enter is not pressed when the queued state is ambiguous
    Given a working target whose profile names the steering method "enter_then_enter"
    And the state of the queued row is ambiguous
    When I send "hello" to the target
    Then no second Enter is pressed
    And the steer result is "sent_not_steered_ambiguous"

  @R-SEND-007
  Scenario: A target that was idle at the check never gets a second Enter
    Given an idle target whose profile names the steering method "enter_then_enter"
    When I send "hello" to the target
    Then no second Enter is pressed

  @R-SEND-007
  Scenario: A queued follow-up refuses the send
    Given an idle target that shows a queued follow-up below an empty prompt row
    When I send "hello" to the target
    Then the send is refused with the reason "unsafe_submit"
    And nothing is typed into the pane
    And the queued follow-up is unchanged

  @R-SEND-007
  Scenario: A send-now footer refuses the send on every tier
    Given an idle target that shows a send-now footer
    When I send "hello" to the target with the kind "claude" and the raw fallback
    Then the send is refused with the reason "unsafe_submit"
    And no key is pressed

  @R-SEND-019
  Scenario: A top rule without the signal the profile names is refused
    Given a profile that names a signal a pasted rule cannot fake
    And an idle target whose top rule lacks that signal
    When I send "hello" to the target
    Then the send is refused with the reason "no_input_frame"

  @R-SEND-019
  Scenario: A top rule with the signal the profile names is accepted
    Given a profile that names a signal a pasted rule cannot fake
    And an idle target whose top rule carries that signal and whose box is empty
    When I check the target
    Then the input box reads as empty

  @R-SEND-019
  Scenario: A profile that names no signal keeps the width check only
    Given a profile that names no such signal
    And an idle target whose top rule passes the width check
    When I check the target
    Then the input box reads as empty

  @R-SEND-021
  Scenario: The send tool names an agent program only by its kind
    Given the help text of the send tool
    When I read the switches that name an agent program
    Then the only such switch is "--kind"

  @R-SEND-021
  Scenario: The herdr skill names no harness
    Given the text of the herdr skill
    When I search it for the names of agent harnesses
    Then it names an agent program only by herdr's kind

  @R-SEND-021
  Scenario: The agent-fleet skill is the one place that maps a harness to its kind
    Given the text of the agent-fleet skill
    When I look for the mapping from a harness to a kind
    Then the mapping is present in that skill

  @R-SEND-023
  Scenario: Text and Enter go in one step
    Given an idle target with an empty box
    When I send "hello" to the target
    Then the text and Enter reach the pane in one command
    And no separate Enter is sent

  @R-SEND-023
  Scenario: The pane state is re-read once after the send
    Given an idle target with an empty box
    When I send "hello" to the target
    Then the pane state is read exactly once after the send
    And the outcome is "sent"

  @R-SEND-023
  Scenario: A prompt that opens after the send makes the outcome unconfirmed
    Given an idle target with an empty box that becomes blocked right after the send
    When I send "hello" to the target
    Then the outcome is "unconfirmed" and not "sent"
    And the report carries "may_have_been_entered" as true
    And the report shows the visible screen
    And the report gives a remedy to read the pane and answer the prompt only with the user's approval

  @R-SEND-023
  Scenario: An unconfirmed send resends nothing and presses no key
    Given a working target whose profile names the steering method "enter_then_enter"
    And the target becomes blocked right after the send
    When I send "hello" to the target
    Then the outcome is "unconfirmed"
    And the message is not sent a second time
    And no key is pressed after the send, the steering Enter included

  @R-SEND-023
  Scenario: Messages waiting for an unconfirmed pane die as not sent
    Given an unconfirmed send to a pane
    And another message from another sender waits for the same pane
    When the unconfirmed send is reported
    Then the waiting message moves to dead with the reason "not_sent_earlier_unconfirmed"
    And the report gives the count of messages not sent

  @R-SEND-023
  Scenario: A failed re-read keeps the outcome sent
    Given an idle target with an empty box whose state cannot be re-read after the send
    When I send "hello" to the target
    Then the outcome is "sent"
    And the report notes the failed read
