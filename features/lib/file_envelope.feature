Feature: Library file envelope
  As a user of the agent-fleet tools
  I want every tool-maintained file to follow one envelope
  So that files, times, addresses, ids, and kinds read the same everywhere

  @R-LIB-010
  Scenario: A tool-maintained file starts with schema then kind
    Given a file written by a tool
    When I read its first two fields
    Then the first field is schema with the integer 1
    And the second field is kind with a file type from the closed list

  @R-LIB-010
  Scenario: A load of a file whose kind is outside the closed list is refused
    Given a file whose kind is not in the closed list of file kinds
    When a tool loads the file
    Then the load is refused

  @R-LIB-010
  Scenario: Every file kind has a generated schema that ships with the format
    Given the list of file kinds
    When I ask for the schema file of each kind
    Then each kind returns a path to a schema in the owning skill's assets folder
    And the schema index lists the kind, its version, and its path

  @R-LIB-010
  Scenario: A write that fails its schema changes nothing
    Given a file on disk and a change that breaks its schema
    When a tool writes the change
    Then the file on disk is unchanged
    And the error code is validation_failed with the schema path

  @R-LIB-010
  Scenario: Every record of an NDJSON file holds schema and kind
    Given a saved-message file with two records
    When I read the records
    Then each record holds schema and kind

  @R-LIB-011
  Scenario: A file in an old format is refused with a named fix
    Given a file in a format the specifications no longer list
    When a tool reads the file
    Then the tool exits 11
    And the remedy names agent-fleet-migrate

  @R-LIB-011
  Scenario: A tool reads only the schema versions it implements
    Given a file whose schema is a version the tool does not implement
    When a tool reads the file
    Then the read is refused with the error "unsupported_file"
    And the exit code is 1

  @R-LIB-011
  Scenario: A command that reads many files collects each refusal
    Given three files of which two are in an old format
    When a tool reads all three
    Then the report names what it read
    And the tool exits 11

  @R-LIB-012
  Scenario: A stored instant has the local offset and whole seconds
    Given a host with a local offset of minus five hours
    When a tool stores a moment
    Then the stored value has the form 2026-12-27T15:04:05-05:00
    And the value has no Z and no fraction

  @R-LIB-012
  Scenario: Instants with different offsets compare as instants
    Given one file with two times written with different offsets for the same instant
    When a tool compares them
    Then they are equal

  @R-LIB-012
  Scenario: A time is read only from a timestamp field
    Given a file whose name and id hold a compact time that differs from its timestamp field
    When a tool reads the moment of the file
    Then the moment is the value of the timestamp field

  @R-LIB-012
  Scenario: A required time is never stored as null
    Given a record with a required time field
    When a tool writes the record
    Then the time field holds an instant and is not null

  @R-LIB-013
  Scenario: Identities resolve to the stored name@fleet form in lowercase
    Given the fleet named in the configuration
    When I resolve the bare name Alpha
    Then the stored address is alpha@ followed by the fleet name in lowercase

  @R-LIB-013
  Scenario: An unresolvable fleet is a usage error
    Given a bare name and no resolvable fleet
    When I resolve the bare name
    Then the tool exits 2

  @R-LIB-013
  Scenario: A counter field holds quoted hex digits and starts at 00
    Given a new task board
    When I read meta.last_id
    Then the value is the quoted string 00

  @R-LIB-013
  Scenario: A field that holds no value is absent and never null
    Given a record with an optional field that has no value
    When a tool writes the record
    Then the field is absent from the file

  @R-LIB-013
  Scenario: Derived fields are not stored
    Given a record whose count could be derived from its items
    When a tool writes the record
    Then the file holds no count field

  @R-LIB-013
  Scenario: A typed reference is a record
    Given a task with a reference to a pull request
    When a tool writes the task
    Then the reference is stored as a record with type and id

  @R-LIB-013
  Scenario: A short agent-only record is stored as NDJSON
    Given a saved message
    When a tool stores it
    Then the file holds one JSON record per line

  @R-LIB-014
  Scenario Outline: An id has its prefix letter and a lowercase hex counter in digit pairs
    Given a new <thing>
    When a tool assigns its id
    Then the id is <first>

    Examples:
      | thing            | first |
      | task             | T-01  |
      | decision card    | D-01  |
      | ruling           | U-01  |
      | work-log entry   | W-01  |
      | saved message    | M-01  |

  @R-LIB-014
  Scenario: A counter widens by a pair after ff
    Given a task board whose last id is ff
    When a tool assigns the next task id
    Then the id is T-0100

  @R-LIB-014
  Scenario: An id is never reused after its item is removed
    Given a task board whose task T-02 was removed and whose last id is 02
    When a tool adds a task
    Then the new id is T-03

  @R-LIB-014
  Scenario: Work-log entry ids restart each day
    Given a work log with entries on one day
    When a tool adds the first entry on the next day
    Then its id is W-01

  @R-LIB-014
  Scenario Outline: A citation names its scope and splits at its last colon
    Given a citation <citation>
    When a tool splits it
    Then the scope is <scope> and the id is <id>

    Examples:
      | citation          | scope      | id   |
      | log-1:D-0f        | log-1      | D-0f |
      | log-1:U-07        | log-1      | U-07 |
      | 2026-12-27:W-03   | 2026-12-27 | W-03 |

  @R-LIB-015
  Scenario: A category field is named type
    Given a decision card and an inbox message
    When I read their category fields
    Then each is named type and none is named kind

  @R-LIB-015
  Scenario: A file kind field names only a file format
    Given the files of every format
    When I read each kind value
    Then each kind value is a file format from the closed list

  @R-LIB-015
  Scenario: Herdr keeps its own kind for an agent program
    Given a send to a herdr agent program
    When I read the switch that names the program
    Then the switch is --kind

  @R-LIB-013
  Scenario: A name or harness is never stored as an agent type
    Given a definition that gives a harness name as an agent type
    When a tool stores the type
    Then the type is refused
