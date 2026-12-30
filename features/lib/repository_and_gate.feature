Feature: Library repository and gate
  As a maintainer of the agent-fleet suite
  I want one repository, one library, one gate, and checked contracts
  So that every skill installs and runs the same way and every rule is tested

  @R-LIB-001
  Scenario: The suite installs as one source that holds the shared library once
    Given the repository checkout
    When I list its top-level skill folders
    Then the folders are agent-fleet, agent-fleet-lib, decision-log, herdr, task-management, and work-log
    And the shared code sits only in the agent-fleet-lib folder

  @R-LIB-002
  Scenario: A tool whose library skill is missing prints a YAML error and exits 13
    Given a copy of a tool in a skills root with no agent-fleet-lib folder
    When I run the tool
    Then the exit code is 13
    And standard output is a YAML record with code skill_missing and retryable false
    And the message names agent-fleet-lib and says to install the agent-fleet skills with dotagents
    And the record has no terminal Error line

  @R-LIB-002
  Scenario: A tool finds its library through the resolved path when the unresolved path has none
    Given a skills root that holds agent-fleet-lib and a tool reached through a symbolic link from another folder
    When I run the tool
    Then the tool starts with agent-fleet-lib scripts first on its module path

  @R-LIB-002
  Scenario: The skill loader reports a missing sibling skill with the roots searched
    Given a skills root with no decision-log skill
    When the loader is asked for the skill decision-log
    Then the error code is skill_missing with exit 13
    And the subject is decision-log
    And the candidates list the roots searched
    And the remedy says to install the whole suite from the repository's git address

  @R-LIB-003
  Scenario: Skill names stay the same and requirements and specifications move with the skills
    Given the repository checkout
    When I read the skill folder names and the documentation folders
    Then each skill keeps its name
    And the requirements and specifications sit in the repository's docs folder

  @R-LIB-004
  Scenario: A tracked file with a home path that names a user fails the private-detail scan
    Given a tracked file that holds a home path with a user name
    When I run the private-detail scan
    Then the scan fails and names the file

  @R-LIB-004
  Scenario: A home path with a placeholder user name passes the private-detail scan
    Given a tracked file that holds a home path with the user name example
    When I run the private-detail scan
    Then the scan passes

  @R-LIB-004
  Scenario: A missing private pattern file skips the local patterns
    Given no private pattern file exists
    When I run the private-detail scan
    Then the output says skipped: no pattern file
    And the scan goes on and passes

  @R-LIB-004
  Scenario: A private pattern that matches is never printed
    Given a private pattern file with one pattern that matches a tracked file
    When I run the private-detail scan
    Then the scan fails and names the file
    And the pattern text appears nowhere in the output

  @R-LIB-005
  Scenario: Shipped tools import only the standard library
    Given the shipped tool scripts
    When I list every module they import
    Then each module is in the Python standard library or in the suite's own skills

  @R-LIB-005
  Scenario: A shipped tool runs with no network
    Given a shipped tool and a host with no network access
    When I run the tool with a valid command
    Then the command completes and exits 0

  @R-LIB-006
  Scenario: The gate stops at the first failing check
    Given a repository state that fails the lint check and the private-detail scan
    When I run the gate
    Then the gate exits non-zero
    And the report names the lint check
    And the later checks do not run

  @R-LIB-006
  Scenario: A suppression comment fails the gate
    Given a skill source file that holds a lint suppression comment
    When I run the suppression scan
    Then the scan fails and names the file

  @R-LIB-006
  Scenario: A requirement with no test fails the traceability check
    Given a requirement id that no test cites
    When I run the traceability check
    Then the check exits 1
    And the report lists the id

  @R-LIB-006
  Scenario: Coverage below 100 percent fails the gate
    Given a test run that covers 99 percent of the skill code
    When the coverage check runs
    Then the check fails

  @R-LIB-068
  Scenario: Each skill lives in its own top-level folder with its own parts
    Given the repository checkout
    When I list the contents of each skill folder
    Then each holds a SKILL.md, scripts, references, and assets
    And the repository also holds docs and tests at its top level

  @R-LIB-068
  Scenario: The gate refuses to run without the tests submodule
    Given a checkout where the tests submodule is not checked out
    When I run the gate
    Then the gate refuses to run and exits non-zero

  @R-LIB-068
  Scenario: A plain clone does not fetch the tests submodule
    Given the remote repository
    When I make a plain clone
    Then the tests folder is empty

  @R-LIB-070
  Scenario: A committed schema that differs from its model fails the gate
    Given a committed schema edited by hand so that it differs from its model
    When I run the contract check
    Then the check fails and names the schema

  @R-LIB-070
  Scenario: A committed schema that matches its model passes
    Given every committed schema is freshly generated from its model
    When I run the contract check
    Then the check passes

  @R-LIB-071
  Scenario: A public function with no stated contract fails the gate
    Given a public function in a tool with no preconditions or postconditions
    When I run the public contract check
    Then the check fails and names the function

  @R-LIB-071
  Scenario: A function whose contract needs an extra package at run time fails the check
    Given a public function whose contract imports a package outside the standard library
    When I run the public contract check
    Then the check fails and names the function

  @R-LIB-071
  Scenario: The symbolic checker finds an input that breaks a contract
    Given a public function with a contract that some input breaks
    When I run the symbolic check
    Then the check fails and shows a breaking input
