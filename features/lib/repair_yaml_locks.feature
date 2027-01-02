Feature: Library repair, YAML, and locks
  As an agent that shares tool-maintained files with other tools and people
  I want hand edits repaired by fixed rules, one YAML reader, and safe writes
  So that no edit is guessed and no write is lost or half done

  @R-LIB-040
  Scenario: A mutating command repairs a hand-edited file and names each repair
    Given a decision log whose keys are out of the schema order
    When I run a mutating command on it
    Then the file is written with the keys in the schema order
    And a repaired note names the file and the step key_order

  @R-LIB-040
  Scenario: A copy of the original is saved before the repair is written
    Given a task file with a timestamp outside the stored form that has one clear reading
    When I run a mutating command on it
    Then a copy of the original bytes exists under the repair folder in the temporary directory
    And a saved_original note names the copy and says to move it somewhere permanent
    And no copy or lock file sits beside the task file

  @R-LIB-040
  Scenario: A dry run reports repairs as would_repair and writes nothing
    Given a decision log with a repairable drift
    When I run a mutating command with --dry-run
    Then a would_repair note names each repair
    And the file is unchanged
    And no repair copy is made

  @R-LIB-040
  Scenario: A file that needs no repair is left alone silently
    Given a decision log that is already in the stored form
    When I run a mutating command on it
    Then no repaired note and no saved_original note is reported

  @R-LIB-040
  Scenario: A read command does not write or copy
    Given a decision log with a repairable drift
    When I run a read command on it
    Then the file is unchanged
    And no repair copy is made
    And a repeated read sees the same drift

  @R-LIB-040
  Scenario: Differing duplicate values are ambiguous and fail with the line
    Given a task file where one key appears twice with different values
    When I run a mutating command on it
    Then the exit code is 1
    And the error subject is the file and the later line, with both line numbers
    And the file is unchanged

  @R-LIB-040
  Scenario: Equal duplicate values drop the later occurrence
    Given a task file where one key appears twice with equal single-line values
    When I run a mutating command on it
    Then the file holds the key once
    And a repaired note reports the repair

  @R-LIB-040
  Scenario: An unknown key is ambiguous and never dropped
    Given a decision log with a key the schema does not list
    When I run a mutating command on it
    Then the exit code is 1
    And the remedy names the one edit that fixes it
    And the file is unchanged

  @R-LIB-040
  Scenario: A derived counter below the highest id is raised
    Given a task file whose meta.last_id is below the highest task id
    When I run a mutating command on it
    Then meta.last_id equals the highest task id
    And a repaired note has the step derived

  @R-LIB-040
  Scenario: A repair copy that cannot be made leaves the file unchanged
    Given a task file with a repairable drift and a temporary directory that cannot be written
    When I run a mutating command on it
    Then the exit code is 1
    And the file is unchanged

  @R-LIB-040
  Scenario: A task whose history does not end on its status does not fail the file
    Given a task file where one task's status_history does not end on its status
    When I run a mutating command on a different task
    Then the command succeeds
    And a field_conflict note names the broken task
    And a change to the broken task is refused as retryable

  @R-LIB-041
  Scenario: A file with no schema or kind in its header is refused as an old format
    Given a task file whose header lacks the schema and kind
    When I run any command that reads it
    Then the exit code is 11
    And the error code is old_format and the subject is the path
    And the remedy names agent-fleet-migrate
    And the file is unchanged, with no lock and no copy

  @R-LIB-041
  Scenario: A schema number lower than supported is an old format
    Given a decision log whose schema number is lower than the supported one
    When I run any command that reads it
    Then the exit code is 11 and the error code is old_format

  @R-LIB-041
  Scenario: A schema number higher than supported is an unsupported file
    Given a decision log whose schema number is higher than the supported one
    When I run any command that reads it
    Then the exit code is 1
    And the error code is unsupported_file and is permanent
    And the error names the supported schema and the file's kind

  @R-LIB-041
  Scenario: A file of a different kind is an unsupported file
    Given a task file that carries the kind of a decision log
    When I run a task command that reads it
    Then the error code is unsupported_file

  @R-LIB-041
  Scenario: A migrated file with a gap is damage, not an old format
    Given a file with a current header and a record missing a required field
    When I run a mutating command on it
    Then the error is a schema failure and not old_format

  @R-LIB-041
  Scenario: The monitor keeps running when it meets an old file
    Given a running monitor and an old-format file in its file set
    When the monitor reads the file set
    Then the monitor reports the degraded condition old_format_file
    And the monitor keeps running

  @R-LIB-041
  Scenario: A fleet config with agents and no role key is old despite its header
    Given a fleet config with a current header and agent entries none of which has a role key
    When I run a tool that reads the config
    Then the error code is old_format

  @R-LIB-050
  Scenario: Comments and key order survive a load and an unchanged dump
    Given a YAML document with comments and keys in a chosen order
    When I load it and dump it without changes
    Then the output is byte-identical to the input

  @R-LIB-050
  Scenario: A new key goes last and a changed value is written canonically
    Given a loaded YAML mapping with comments
    When I add a key and change one value
    Then the new key is the last key
    And the comments of the other entries are kept

  @R-LIB-050
  Scenario: CRLF is read as LF and written back as CRLF
    Given a YAML file written with CRLF line ends
    When I load it, change a value, and write it
    Then the file is written with CRLF throughout

  @R-LIB-050
  Scenario: A flow collection is repaired to block style
    Given a YAML document with a one-line flow sequence
    When I load it
    Then the data holds the sequence items
    And the repairs list the line of the flow collection

  @R-LIB-050
  Scenario Outline: Anything outside the subset is rejected with the line
    Given a YAML document holding <feature> on line 2
    When I load it
    Then a YamlLiteError names line 2

    Examples:
      | feature              |
      | an anchor            |
      | an alias             |
      | a tag                |
      | a second document    |
      | a tab in indentation |
      | a duplicate key      |

  @R-LIB-050
  Scenario: A file that is not UTF-8 text is rejected
    Given a file of bytes that are not UTF-8 text
    When I load it
    Then a YamlLiteError is raised

  @R-LIB-051
  Scenario: A value that breaks a schema is reported with its JSON path
    Given a schema that requires a string field and a document holding a number there
    When I validate the document
    Then a SchemaValidationError names the JSON path of the field

  @R-LIB-051
  Scenario: All errors are listed by iter_errors
    Given a schema and a document with two separate faults
    When I list the errors
    Then both faults are listed

  @R-LIB-051
  Scenario: A keyword outside the subset raises SchemaError when it is reached
    Given a schema that uses a keyword the subset does not support
    When I validate a document that reaches that keyword
    Then a SchemaError is raised

  @R-LIB-051
  Scenario: A boolean is never a number
    Given a schema that requires a number
    When I validate a document holding true there
    Then validation fails

  @R-LIB-051
  Scenario: An enum reference to a closed list is checked
    Given a schema whose field refers to a closed list
    When I validate a document holding a value outside that list
    Then validation fails

  @R-LIB-051
  Scenario: An extension annotation never raises an error
    Given a schema with an x- annotation on a field
    When I validate a conforming document
    Then validation passes

  @R-LIB-051
  Scenario: An enum value in the wrong case goes through the repair steps before refusal
    Given a schema with an enum field and a document holding a value in the wrong case
    When a mutating command loads the file
    Then the value is repaired to the listed one and written at the next save

  @R-LIB-052
  Scenario: No suite code reads YAML except the in-repository reader
    Given the shipped source of the suite
    When I list the modules that import a YAML or schema package or parse YAML text
    Then the only such code is the in-repository yaml_lite and schema validator

  @R-LIB-053
  Scenario: A write takes the shared lock and replaces the file atomically
    Given a shared file and a writer that holds the lock for it
    When a second writer tries to write the same file
    Then the second writer waits for the lock

  @R-LIB-053
  Scenario: The lock file lives under the state folder, not beside the target
    Given a shared file and a state folder set in the environment
    When a command writes the file
    Then a lock file named from the hash of the resolved path and the file name exists under agent-tool-locks in the state folder
    And no lock file sits beside the target

  @R-LIB-053
  Scenario: A waiter fails with lock_timeout and changes nothing
    Given a lock held for longer than the waiter's timeout
    When a writer tries to write the file
    Then the error code is lock_timeout
    And the file is unchanged

  @R-LIB-053
  Scenario: A reader does not wait for the lock
    Given a shared file whose lock is held by a writer
    When a reader reads the file
    Then the reader returns the current content at once

  @R-LIB-053
  Scenario: A write replaces the file with the target's permissions kept
    Given a shared file with restricted permissions
    When a command writes the file
    Then the file keeps its permissions and its content is the new text

  @R-LIB-053
  Scenario: A checked dump keeps the last good copy away from the target
    Given a YAML file written through the checked dump
    When the write finishes
    Then a copy of the written text exists under agent-tool-good in the state folder
    And no such copy sits beside the file

  @R-LIB-054
  Scenario: A tool-written YAML file starts with the do-not-edit comment once
    Given a tool-maintained YAML file that has no do-not-edit comment and holds a comment and a key
    When a tool writes the file twice
    Then the first line is the comment naming the skill and the script that change the file
    And the comment appears once in the file
    And the file's other comment and its key are unchanged
