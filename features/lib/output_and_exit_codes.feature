Feature: Library output and exit codes
  As a caller of the agent-fleet tools
  I want one output shape and one exit code table
  So that programs and people read results the same way in every tool

  @R-LIB-020
  Scenario: A command prints exactly one YAML document by default
    Given a tool command that succeeds
    When I run it with no format switch
    Then standard output is exactly one YAML document with no text outside it

  @R-LIB-020
  Scenario Outline: JSON is printed only when asked
    Given a tool command that succeeds
    When I run it with <switch>
    Then standard output is the same document as JSON with the same keys and codes

    Examples:
      | switch          |
      | --json          |
      | --format json   |
      | --output json   |

  @R-LIB-020
  Scenario: The send tool prints one JSON line by default and YAML on request
    Given a herdr_send.py command that succeeds
    When I run it with no format switch
    Then standard output is one JSON line
    And running it with --yaml prints YAML instead

  @R-LIB-020
  Scenario: A list result holds only items in one shape
    Given a listing command with several results
    When I run it
    Then the document has an items key whose entries share one shape

  @R-LIB-021
  Scenario: A field keeps one type
    Given a result whose value is unknown
    When a tool prints it
    Then a separate status field says unknown and the value field is absent

  @R-LIB-021
  Scenario: An error is a record with a code from the closed list
    Given a command that fails
    When I read its error record
    Then it has a code from the closed error list, a one-sentence message, a subject, and retryable

  @R-LIB-021
  Scenario: A remedy gives its command as an argument list
    Given an error that offers a remedy
    When I read the remedy
    Then it has a label and a command that is a list of arguments

  @R-LIB-021
  Scenario: A refusal reason is a closed code with the remedy in a separate field
    Given a refused command
    When I read the refusal
    Then the reason is a closed code and the remedy is its own field

  @R-LIB-022
  Scenario: A tool does not act on the wording of a message
    Given two records that differ only in the wording of their message
    When a tool reads them
    Then it treats both the same

  @R-LIB-022
  Scenario: A service log line is one YAML flow mapping
    Given a running service that logs an event
    When I read the log line
    Then it is one line holding a YAML flow mapping with component and event

  @R-LIB-022
  Scenario: A check report is a document
    Given a check command with findings
    When I run it
    Then the findings are in the YAML document and not in free text

  @R-LIB-023
  Scenario: A list is capped at 20 items by default and shows all on request
    Given a listing with 25 items
    When I run it with no switch
    Then 20 items are shown in their original order
    And truncated reports shown 20 and total 25
    And a rerun argument list contains --all
    When I run it with --all
    Then all 25 items are shown

  @R-LIB-023
  Scenario: Problems come first and fine items are counted
    Given a check with two problems and six fine items
    When I run it with no switch
    Then the two problems are listed first in their original order
    And the fine items are counted and not listed

  @R-LIB-023
  Scenario: Fine items are listed with --all but never capped
    Given a check with two problems and thirty fine items
    When I run it with --all
    Then all thirty fine items are listed

  @R-LIB-023
  Scenario: The summary is a field with counts and one text line
    Given a listing of three tasks
    When I run it
    Then summary holds the counts as separate values and the text 3 tasks listed

  @R-LIB-023
  Scenario: An empty listing says no items match
    Given a listing with no matches
    When I run it
    Then the summary text is no tasks match

  @R-LIB-023
  Scenario: Output over 200 lines is saved to a file and announced
    Given a command whose document is 250 lines
    When I run it
    Then standard output holds an output record with saved_to and lines 250 and a summary
    And the saved file holds the whole document

  @R-LIB-023
  Scenario: A saved output file is private to the user
    Given a command whose document is over 200 lines
    When I run it
    Then the saved file sits in a folder with mode 0700

  @R-LIB-023
  Scenario: Saved output older than 30 days is deleted on the next save
    Given a saved output file last modified 31 days ago
    When a command saves new long output
    Then the old file is deleted

  @R-LIB-023
  Scenario: A foreign-owned output folder is refused and the document is printed whole
    Given an output folder owned by another user
    When a command with long output runs
    Then the whole document is printed
    And the notes hold an output_not_saved note

  @R-LIB-024
  Scenario: The exit code table is published once with one meaning per code
    Given the published exit code table
    When I read its rows
    Then each row has a code, name, meaning, and remedy
    And no two rows share a code

  @R-LIB-024
  Scenario Outline: A listed condition exits with its code
    Given a command that hits the <name> condition
    When I run it
    Then the exit code is <code>

    Examples:
      | name             | code |
      | usage_error      | 2    |
      | refused_retryable | 10  |
      | old_format       | 11   |
      | lock_held        | 12   |
      | missing_skill    | 13   |
      | target_not_ready | 14   |
      | budget_refused   | 15   |
      | integrity_failure | 16  |
      | approval_required | 17  |

  @R-LIB-024
  Scenario: The help command prints the table or one row
    Given any tool
    When I run help exit-codes 13
    Then standard output is the row for code 13 named missing_skill

  @R-LIB-024
  Scenario: No tool exits with a retired number
    Given every tool and every failure it can report
    When I collect the exit codes
    Then none is 3, 4, 20, 21, 30 to 35, 50 to 52, 78, 80, 81, or 124

  @R-LIB-024
  Scenario: A check whose findings need attention exits 1 with no error record
    Given a check command with findings
    When I run it
    Then the exit code is 1
    And the findings are in the document with no error record
