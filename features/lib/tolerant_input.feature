Feature: Library tolerant input
  As an agent that calls the suite's tools
  I want near-miss input fixed and reported, and only real ambiguity refused
  So that one intended action is one call

  @R-LIB-030
  Scenario: A root switch given after its subcommand is moved to the level that declares it
    Given a tool with a root switch declared only at the root level and a subcommand
    When I run the subcommand first and the root switch after it
    Then the command runs as if the root switch came first
    And a normalized note names the switch and its new position

  @R-LIB-030
  Scenario: A synonym switch is replaced by its canonical switch
    Given a tool whose synonym table maps the switch --desc to --description
    When I run a command with --desc and a value
    Then the command runs with --description and that value
    And a normalized note names the synonym and the canonical switch

  @R-LIB-030
  Scenario: A prefix of a switch is not expanded
    Given a tool with a switch named --description
    When I run a command that changes a file with the switch --descr and a value
    Then the exit code is 2
    And the record has code unknown_switch and the subject --descr

  @R-LIB-030
  Scenario: A switch repeated with different values is refused naming both values
    Given a tool with a root switch declared only at the root level
    When I run a command that gives the root switch twice with different values
    Then the exit code is 2
    And the error names both values
    And the corrected example keeps the switch once as a placeholder

  @R-LIB-030
  Scenario: A switch repeated with equal values is collapsed
    Given a tool with a root switch declared only at the root level
    When I run a command that gives the root switch twice with the same value
    Then the command runs with the switch once
    And a dropped note reports the collapse

  @R-LIB-031
  Scenario: A choice value in the wrong case is accepted
    Given a tool with a switch whose values are a closed list of lowercase words
    When I run a command giving one of the words in upper case
    Then the command runs with the listed word
    And a normalized note reports the case fold

  @R-LIB-031
  Scenario: An option letter in lower case is read as its upper-case letter
    Given a tool with an option whose letters are A, B, and C
    When I run a command giving the letter b
    Then the command runs with the letter B

  @R-LIB-031
  Scenario: An id prefix folds to upper case and its hex digits to lower case
    Given a tool that takes a decision card id
    When I run a command giving the id d-0F
    Then the command runs with the id D-0f

  @R-LIB-031
  Scenario: Two choices equal ignoring case are an error naming every candidate
    Given a closed list with two entries that differ only by case
    When I run a command giving a value that matches both ignoring case
    Then the exit code is 2
    And the error names both entries as candidates

  @R-LIB-032
  Scenario: A task added with no status becomes pending
    Given a task file with no tasks
    When I add a task with a title and no status
    Then the stored task has the status pending
    And a note with the step "default" is reported

  @R-LIB-032
  Scenario: A derivable switch left out is filled and reported
    Given a tool whose caller can be derived from the environment
    When I run a command that gives no caller switch
    Then the command runs with the derived caller
    And a defaulted note names the source of the value

  @R-LIB-032
  Scenario Outline: The common timestamp forms are accepted
    Given a tool with a timestamp switch
    When I run a command giving the timestamp "<given>"
    Then the command stores the instant <instant> with the host's local offset
    And a defaulted note reports the input when its form was not canonical

    Examples:
      | given                      | instant                    |
      | 2026-03-04T05:06:07Z       | 2026-03-04 05:06:07 UTC    |
      | 2026-03-04 05:06           | 2026-03-04 05:06:00 UTC    |
      | 2026-03-04t05:06:07.123456 | 2026-03-04 05:06:07 UTC    |
      | 2026-03-04T05:06:07+0100   | 2026-03-04 04:06:07 UTC    |
      | 2026-03-04T05:06:07+01     | 2026-03-04 04:06:07 UTC    |

  @R-LIB-032
  Scenario: A date alone given as a timestamp is a usage error naming the accepted form
    Given a tool with a timestamp switch
    When I run a command giving the value 2026-03-04 as the timestamp
    Then the exit code is 2
    And the error names the accepted timestamp form

  @R-LIB-033
  Scenario: A usage error shows a corrected example
    Given a tool with a required switch and a command that needs it
    When I run the command without the required switch and with an unrecognised switch
    Then the exit code is 2
    And the record has a usage, a message, and a remedies command
    And the remedies command drops the unrecognised switch and ends with the required switch and a placeholder

  @R-LIB-033
  Scenario: A rejected choice is shown in the corrected example as its choices
    Given a tool with a switch whose values are a, b, or c
    When I run a command giving the value z for that switch
    Then the exit code is 2
    And the remedies command shows the switch with the placeholder <a|b|c>

  @R-LIB-033
  Scenario: An ambiguity stays an error and names its candidates
    Given a tool with two switches that both match an alias
    When I run a command that uses the alias
    Then the exit code is 2
    And the error is retryable and names both switches as candidates
    And nothing is changed

  @R-LIB-030
  Scenario: An unknown switch on a command that changes something is refused before anything else
    Given a tool with a command that changes a file
    When I run the command with an unknown switch one edit away from a real switch
    Then the exit code is 2
    And the record has code unknown_switch and is retryable
    And the file is unchanged

  @R-LIB-030
  Scenario: An unknown switch on a read-only command is stripped with one note
    Given a tool with a command that changes nothing
    When I run the command with an unknown switch and a value
    Then the command runs without the switch and its value
    And exactly one unknown_key_stripped note is reported

  @R-LIB-034
  Scenario: An escaped line break in free text is read as a line break
    Given a tool with a free-text switch
    When I run a command giving the text "first\nsecond"
    Then the stored text has two lines, first and second
    And one normalized note names the switch

  @R-LIB-034
  Scenario: Text read from standard input keeps its backslash-n unchanged
    Given a tool with a free-text switch that reads standard input
    When I pipe the text "first\nsecond" to the tool as that switch's value
    Then the stored text is the one line first\nsecond

  @R-LIB-034
  Scenario: Event text is folded to one line
    Given a tool that records an event with a detail text
    When I record an event whose detail has two lines
    Then the stored detail is one line with the lines joined by " / "
    And a folded_breaks note is reported

  @R-LIB-034
  Scenario: Event text left empty after folding is refused
    Given a tool that records an event with a detail text
    When I record an event whose detail holds only line breaks and spaces
    Then the value is refused
    And nothing is recorded

  @R-LIB-035
  Scenario: A document on standard input is run as the tool's operations
    Given a tool with subcommands and a document that lists two operations
    When I pipe the document to the tool
    Then both operations run in order
    And the result lists each operation with the status done
    And the exit code is 0

  @R-LIB-035
  Scenario: A document is read from the file named by --input
    Given a document file that holds one operation
    When I run the tool with --input and the file name
    Then the operation runs and the result lists it as done

  @R-LIB-035
  Scenario: A problem in any operation fails the whole batch before anything runs
    Given a document whose second operation has an unknown option
    When I run the tool with the document
    Then the exit code is 2
    And the problems are listed by operation position, subcommand, key, and cause
    And the first operation has not run

  @R-LIB-035
  Scenario: The first failing operation stops the batch
    Given a document of three operations whose second fails when it runs
    When I run the tool with the document
    Then the first operation is done, the second is failed, and the third is skipped
    And the exit code is the failing operation's code

  @R-LIB-035
  Scenario: Command-line switches override document keys
    Given a document that sets an option and a command line that sets the same option differently
    When I run the tool with both
    Then the command line value is used

  @R-LIB-035
  Scenario: A terminal is not read as input
    Given a tool run from a terminal with no document and no operation
    When the tool starts
    Then it does not wait for input

  @R-LIB-035
  Scenario: A pipe that ends with nothing written is no input at once
    Given a tool run with an empty pipe on standard input and a wait of 2 seconds
    When the tool starts
    Then the tool goes on without waiting for the wait to run out

  @R-LIB-035
  Scenario: Piped input that is not a valid document is a usage error
    Given a tool with subcommands
    When I pipe text that is not a document and name no operation
    Then the exit code is 2

  @R-LIB-035
  Scenario: A rejected wait setting is reported and the next source is used
    Given the environment sets the standard input wait to a negative number
    When I run a tool with piped input
    Then a source_ignored note names the source and the rejected value
    And the next source sets the wait

  @R-LIB-036
  Scenario: A word-order swap of a switch is accepted
    Given a tool with a switch named --append-description
    When I run a command with --description-append and a value
    Then the command runs with --append-description and that value
    And a normalized note reports the alias

  @R-LIB-036
  Scenario: A singular form of a plural switch is accepted
    Given a tool with a switch named --add-tags
    When I run a command with --add-tag and a value
    Then the command runs with --add-tags and that value

  @R-LIB-036
  Scenario: A name from the shared synonym list is accepted
    Given the shared synonym list maps --rm to a tool's remove switch
    When I run the command with --rm
    Then the command runs with the canonical remove switch
    And a normalized note reports the alias

  @R-LIB-036
  Scenario: A command table wins over the tool-wide table
    Given a tool-wide synonym and a per-command synonym with the same name for different switches
    When I run that command with the synonym
    Then the per-command switch is used

  @R-LIB-036
  Scenario: Help names only the canonical switch
    Given a tool with a switch that has aliases
    When I ask for the tool's help
    Then the help lists the canonical switch
    And the help lists none of its aliases

  @R-LIB-036
  Scenario: An alias that matches two switches is refused as ambiguous
    Given an alias that matches two switches of one command
    When I run the command with the alias
    Then the exit code is 2
    And both switches are listed as candidates

  @R-LIB-036
  Scenario: An unmatched switch gets did-you-mean candidates
    Given a tool with several declared switches
    When I run a command with a mistyped switch that matches none
    Then the exit code is 2
    And the candidates come from the close-match rule over the declared switches

  @R-LIB-036
  Scenario: Several synonyms from the owner's list resolve to their canonical switches
    Given the shared synonym list
    When I run commands with --desc, --msg, --yes, --grep, and --path
    Then they run as --description, --text, --force, --search, and --file
