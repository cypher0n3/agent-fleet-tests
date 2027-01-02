Feature: Pi plugin
  The pi plugin runs kickoff for an agent and links the suite's skills when none is installed.

  @R-PI-001
  Scenario: The package names the plugin as its only extension
    Given the repository's package file
    When pi reads the package
    Then the package names the pi plugin as its only extension
    And the package lists no skills
    And the package has no runtime dependencies
    And any other plugin file is a helper module beside it under "plugins/pi"

  @R-PI-002 @R-PI-010
  Scenario Outline: Kickoff runs in an agent's folder at session start
    Given a session whose folder is <folder>
    When the session starts
    Then kickoff runs once in that folder
    And the agent receives its output as one saved message before the run starts

    Examples:
      | folder                        |
      | agents/builder1               |
      | agents/+builders/builder1     |
      | agents/builder1/docs          |

  @R-PI-009 @R-PI-010
  Scenario: Kickoff runs once after a compaction
    Given a session in an agent's folder
    When the session compacts
    Then kickoff runs once
    And the agent receives its output

  @R-PI-017
  Scenario: A compaction in the middle of a run adds the output to the next request
    Given a session in an agent's folder
    And the agent is in the middle of a run
    When the session compacts
    Then the next request carries the kickoff output
    And the output is saved in the session when that turn ends
    And no message is queued and no extra turn starts

  @R-PI-022
  Scenario: A failed request runs kickoff again at the next prompt
    Given a session in an agent's folder
    And the agent is in the middle of a run
    And the session has compacted
    And the request that carried the kickoff output fails
    When the next prompt arrives
    Then kickoff runs again

  @R-PI-018
  Scenario: A compaction after the agent finished runs a fresh kickoff at the next prompt
    Given a session in an agent's folder
    And the agent has finished
    When the session compacts
    And the next prompt arrives
    Then a fresh kickoff runs
    And no output was held from before the prompt
    And no extra turn starts

  @R-PI-020
  Scenario: A compaction proposed at the end of a turn runs kickoff in that step
    Given a session in an agent's folder
    When a compaction is proposed at the end of a turn
    Then kickoff runs in that step
    And its output is saved at once

  @R-PI-020
  Scenario: Esc stops a kickoff run at the end of a turn
    Given a session in an agent's folder
    And a compaction is proposed at the end of a turn
    And kickoff is running
    When the user presses Esc
    Then the run is stopped

  @R-PI-020
  Scenario: A kickoff run at the end of a turn stops at 120 seconds
    Given a session in an agent's folder
    And a compaction is proposed at the end of a turn
    And kickoff runs longer than 120 seconds
    Then the run is stopped at 120 seconds

  @R-PI-023
  Scenario: A kickoff before a prompt cannot be stopped with Esc
    Given a session in an agent's folder
    And kickoff is running before a prompt
    When the user presses Esc
    Then the run continues

  @R-PI-023
  Scenario: A kickoff before a prompt stops at 120 seconds
    Given a session in an agent's folder
    And kickoff runs longer than 120 seconds before a prompt
    Then the run is stopped at 120 seconds

  @R-PI-024
  Scenario: Two compactions at one boundary share one run
    Given a session in an agent's folder
    When two compactions are saved at one boundary
    Then kickoff runs once

  @R-PI-015
  Scenario: Returning to an earlier point runs kickoff when the branch has none after its latest compaction
    Given a session in an agent's folder
    And the session has compacted
    And the current branch has no kickoff after its latest compaction
    When the user returns to an earlier point with "/tree"
    Then kickoff runs once

  @R-PI-015
  Scenario: A branch that already has kickoff after its latest compaction runs none
    Given a session in an agent's folder
    And the current branch has a kickoff after its latest compaction
    When the user returns to an earlier point with "/tree" on that branch
    Then kickoff does not run

  @R-PI-016
  Scenario: A reload does not repeat kickoff
    Given a session in an agent's folder
    And kickoff has run on the current branch
    When the session is reloaded
    Then kickoff does not run

  @R-PI-019
  Scenario: A session that is not saved gets no kickoff
    Given a session in an agent's folder started with "--no-session"
    When the session starts
    Then kickoff does not run
    And the agent receives no kickoff message

  @R-PI-010
  Scenario: Kickoff that exits 1 still gives the agent its output
    Given a session in an agent's folder
    And kickoff exits 1 with output
    When the session starts
    Then the agent receives that output
    And the user is not warned

  @R-PI-010
  Scenario: Output over the limit is cut and the cut is marked
    Given a session in an agent's folder
    And kickoff prints more than 40000 characters
    When the session starts
    Then the agent receives the first 40000 characters
    And the text marks the cut

  @R-PI-003 @R-PI-028
  Scenario Outline: Kickoff does not run outside an agent's folder
    Given a session whose folder is <folder>
    And the "agents" folder <data>
    When the session starts
    Then kickoff does not run
    And the agent receives no kickoff message

    Examples:
      | folder                  | data                   |
      | repos/app               | holds a "_data" folder |
      | agents                  | holds a "_data" folder |
      | agents/+builders        | holds a "_data" folder |
      | other/builder1          | holds a "_data" folder |
      | agents/builder1         | holds no "_data" folder |
      | agents/+builders/peer1  | holds no "_data" folder |
      | agents/_shared          | holds a "_data" folder |
      | agents/.cache           | holds a "_data" folder |
      | agents/+builders/_tmp   | holds a "_data" folder |
      | agents/b/.git           | holds a "_data" folder |
      | agents/+l/+m/n          | holds a "_data" folder |

  @R-PI-004 @R-PI-011
  Scenario: A failing kickoff is shown with its exit code, output, and command
    Given a session in an agent's folder
    And kickoff exits 2 with output "boom"
    When the session starts
    Then the agent receives the exit code 2, the output "boom", and the command
    And the user is warned

  @R-PI-004 @R-PI-011
  Scenario: A kickoff that takes longer than 120 seconds is a failure
    Given a session in an agent's folder
    And kickoff runs longer than 120 seconds
    When the session starts
    Then the run is stopped
    And the agent receives the signal, the output so far, and the command
    And the user is warned

  @R-PI-004 @R-PI-011
  Scenario: A kickoff stopped with Esc reports the signal and does not warn the user
    Given a session in an agent's folder
    And kickoff is stopped with Esc
    Then the agent receives the signal in place of an exit code, the output so far, and the command
    And the user is not warned

  @R-PI-029
  Scenario: An Esc stop at turn end counts as the kickoff for that compaction
    Given a session in an agent's folder
    And a compaction is proposed at the end of a turn
    And kickoff is stopped with Esc
    Then the stop report counts as the kickoff for that compaction
    And the report's text tells the agent to run the kickoff command itself
    And kickoff is not due again for that compaction

  @R-PI-030
  Scenario: Esc during the kickoff for a request after a mid-run compaction ends the request
    Given a session in an agent's folder
    And the agent is in the middle of a run
    And the session has compacted
    When the user presses Esc during the kickoff for the next request
    Then the request ends
    And nothing is saved in the session
    And the next prompt runs kickoff afresh

  @R-PI-031
  Scenario Outline: A run stopped for another reason reports that cause
    Given a session in an agent's folder
    And kickoff is stopped because <cause>
    Then the agent receives <report> with the signal, the output so far, and the command

    Examples:
      | cause               | report             |
      | it passed the output cap | the output cap |
      | it was killed by force   | the forced kill |
      | the cause is unknown     | "stopped (killed)" |

  @R-PI-025 @R-PI-004 @R-PI-011
  Scenario Outline: A kickoff that exits 0 or 1 with empty output is a failure
    Given a session in an agent's folder
    And kickoff exits <code> with empty standard output
    When the session starts
    Then the agent receives the exit code <code>, the output so far, and the command
    And the user is warned

    Examples:
      | code |
      | 0    |
      | 1    |

  @R-PI-005 @R-PI-012
  Scenario: No suite skill installed links the package's copies
    Given a skills folder holding none of the six suite skills
    And the package holds its own kickoff script
    When the plugin starts
    Then the six skills are linked into the skills folder
    And the user is told

  @R-PI-005
  Scenario: A package without its kickoff script links nothing
    Given a skills folder holding none of the six suite skills
    And the package does not hold its own kickoff script
    When the plugin starts
    Then nothing is linked

  @R-PI-006
  Scenario: An installed suite skill is left as it is
    Given a skills folder holding one suite skill
    When the plugin starts
    Then that skill is unchanged
    And no other skill is linked beside it

  @R-PI-007
  Scenario: The missing skills are named when only some are installed
    Given a skills folder holding all suite skills but herdr and work-log
    When the plugin starts
    Then the user is told that herdr and work-log are missing

  @R-PI-008
  Scenario Outline: A skills folder that another installer keeps is left alone
    Given a skills folder where <marker> exists
    And none of the six suite skills is installed
    When the plugin starts
    Then nothing in the skills folder changes

    Examples:
      | marker                |
      | ~/.agents/.git        |
      | ~/.agents/skills/_lib |

  @R-PI-008 @R-PI-007
  Scenario: A kept skills folder with some skills installed links nothing and names the missing ones
    Given a skills folder where "~/.agents/.git" exists
    And the skills folder holds all suite skills but herdr
    When the plugin starts
    Then nothing in the skills folder changes
    And the user is told that herdr is missing

  @R-PI-006
  Scenario: A dangling link counts as an installed skill
    Given a skills folder holding none of the six suite skills but a dangling link named "herdr"
    When the plugin starts
    Then the dangling link is unchanged
    And no skill is linked
    And the user is told which skills are missing

  @R-PI-005
  Scenario: An absent skills folder is created
    Given no skills folder exists
    And the package holds its own kickoff script
    When the plugin starts
    Then the skills folder is created
    And the six skills are linked into it

  @R-PI-005 @R-PI-021 @R-PI-027
  Scenario: A link that fails partway is rolled back
    Given a skills folder holding none of the six suite skills
    And the link of "herdr" fails after the links before it were made
    When the plugin starts
    Then the links made in that run are removed
    And no other entry in the skills folder changes
    And the user is told that the link of "herdr" failed

  @R-PI-021
  Scenario: A rollback leaves a link that no longer resolves to the package's copy
    Given a skills folder holding none of the six suite skills
    And the link of "work-log" fails after the links before it were made
    And another process repoints the link "agent-fleet" the plugin made to another target
    When the plugin starts
    Then the link "agent-fleet" is unchanged
    And the other links made in that run are removed

  @R-PI-026
  Scenario: A rollback tolerates a link that is already gone
    Given a skills folder holding none of the six suite skills
    And the link of "work-log" fails after the links before it were made
    And another process removes the link "agent-fleet" the plugin made
    When the plugin starts
    Then the other links made in that run are removed
    And no error is reported for the link that was already gone

  @R-PI-026
  Scenario: A rollback continues past a failed removal
    Given a skills folder holding none of the six suite skills
    And the link of "work-log" fails after the links before it were made
    And the removal of the link "agent-fleet" fails
    When the plugin starts
    Then the remaining links made in that run are still removed

  @R-PI-027
  Scenario: The first skill whose link failed is reported
    Given a skills folder holding none of the six suite skills
    And the link of "herdr" fails
    And the link of "work-log" fails
    When the plugin starts
    Then the user is told that the link of "herdr" failed first

  @R-PI-013
  Scenario: Only the plugin's own links present adds the missing ones
    Given a skills folder holding links to the package's copies of three suite skills
    And the other three suite skills are absent
    When the plugin starts
    Then the three missing skills are linked
    And the three existing links are unchanged
    And the user is told

  @R-PI-013 @R-PI-006
  Scenario: A link to another target is not the plugin's own
    Given a skills folder holding a link to the package's copy of "herdr"
    And a link named "work-log" pointing outside the package
    When the plugin starts
    Then no skill is linked
    And every existing entry is unchanged
    And the user is told which skills are missing

  @R-PI-014
  Scenario: A link another process made first with the same target counts as success
    Given a skills folder holding none of the six suite skills
    And another process makes the link "herdr" with the same target just before the plugin links it
    When the plugin starts
    Then the link of "herdr" counts as success
    And the plugin reports no failure

  @R-PI-014
  Scenario: An entry another process made first with another target is a failure
    Given a skills folder holding none of the six suite skills
    And another process makes "herdr" with another target just before the plugin links it
    When the plugin starts
    Then the link of "herdr" fails
    And the entry made by the other process is unchanged

  @R-PI-021
  Scenario: A link another process made first survives a later failure
    Given a skills folder holding none of the six suite skills
    And another process makes the link "agent-fleet" with the same target just before the plugin links it
    And the link of "work-log" fails
    When the plugin starts
    Then the links the plugin made in that run are removed
    And the link "agent-fleet" made by the other process remains
    And the user is told that the link of "work-log" failed
