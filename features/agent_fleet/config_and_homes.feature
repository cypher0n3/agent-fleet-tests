Feature: Fleet configuration and agent homes
  As a fleet user
  I want the configuration, agent homes, and inboxes laid out by fixed rules
  So that every tool finds the same files and the same agent identity

  @R-CFG-001
  Scenario: Configuration lives in one XDG folder with one file per area
    Given the XDG config home is set to a temporary folder
    When a tool resolves the configuration paths
    Then the configuration folder is "agent-fleet" under that XDG config home
    And the fleets, backends, cli, and todos-config files are each named inside that folder

  @R-CFG-001
  Scenario: A blank XDG config variable is read as unset
    Given the XDG config home variable is set to an empty string
    When a tool resolves the configuration paths
    Then the configuration folder is "agent-fleet" under the "~/.config" folder

  @R-CFG-001
  Scenario: Each fleet has its own folder
    Given a fleets file with two fleets that name different folders
    When a tool selects each fleet in turn
    Then each fleet reads the configuration from its own folder

  @R-CFG-002
  Scenario: An unknown key is refused naming the key
    Given a fleet configuration with an unknown top-level key "colour"
    When the configuration is validated
    Then validation fails
    And the error names the key "colour"

  @R-CFG-002
  Scenario: An agent entry with an unknown key is refused
    Given a fleet configuration whose agent entry has the key "home"
    When the configuration is validated
    Then validation fails
    And the error names the key "home"

  @R-CFG-002
  Scenario: A purpose longer than 300 characters is refused
    Given a fleet configuration whose agent entry has a purpose of 301 characters
    When the configuration is validated
    Then validation fails
    And the error names the key "purpose"

  @R-CFG-002
  Scenario: A valid configuration passes the schema
    Given a fleet configuration with the required envelope and one valid agent entry
    When the configuration is validated
    Then validation passes

  @R-CFG-003
  Scenario: An agent's instruction file is at a fixed path
    Given a fleet with an agent named "scout" that is not in a lane
    When the agent's paths are resolved
    Then the agents file is "agents/scout/AGENTS.md" under the work root

  @R-CFG-003
  Scenario: The default inbox template places the inbox in the agent's home
    Given a fleet with no custom inbox template and an agent named "scout"
    When the agent's paths are resolved
    Then the inbox is "agents/scout/_inbox/" under the work root

  @R-CFG-003
  Scenario Outline: The inbox template accepts only its closed placeholders
    Given a fleet configuration whose inboxes path is "<template>"
    When the configuration is validated
    Then validation fails
    And the error names the key "paths.inboxes"

    Examples:
      | template                  |
      | {root}/{other}/_inbox/    |
      | /var/inbox/{name}/        |
      | ../outside/{name}/_inbox/ |

  @R-CFG-003
  Scenario: The as-written name placeholder fills the template with the name as written
    Given a fleet whose inboxes template is "{root}/{Name}/_inbox/" and an agent entry written as "Scout"
    When the agent's paths are resolved
    Then the inbox path uses the name "Scout" as written

  @R-CFG-004
  Scenario: Names match case-insensitively
    Given a fleet with an agent named "scout"
    When a tool looks up the agent as "SCOUT"
    Then the lookup finds the agent "scout"
    And the agent keeps its configured spelling

  @R-CFG-004
  Scenario: Names that differ only in case are refused naming both spellings
    Given a fleet configuration with agents "scout" and "Scout"
    When the configuration is validated
    Then validation fails
    And the error names both "scout" and "Scout"

  @R-CFG-005
  Scenario: Identity follows the working directory
    Given a fleet with an agent named "scout" whose home exists
    When kickoff runs from a subdirectory of that home
    Then the identified agent is "scout"

  @R-CFG-005
  Scenario: Kickoff fails listing known agents when no home matches
    Given a fleet with agents "scout" and "pilot"
    When kickoff runs from a folder that is not inside any agent home
    Then kickoff fails
    And the error lists the known agents "scout" and "pilot"

  @R-CFG-005
  Scenario: A folder whose name starts with an underscore is never an agent folder
    Given an agents folder that holds a folder named "_data" and a folder named "scout"
    When agent folders are discovered
    Then the discovered agent folders are only "scout"

  @R-CFG-005
  Scenario: A lane folder or data folder is not a home
    Given a fleet with a lane "builders" and a data folder "_data"
    When kickoff runs from the lane folder "+builders"
    Then kickoff fails because no agent home matches

  @R-CFG-005
  Scenario: Discovery infers nothing from folder names
    Given an agents folder holding a folder "builder1" that has no agents map entry
    When agent folders are discovered
    Then the folder "builder1" is reported as having no entry
    And no agent is inferred for it

  @R-CFG-005
  Scenario: An underscore-prefixed name is never recorded as the agent in a decision-log answer
    Given the working directory is inside a folder whose name starts with an underscore
    When a decision-log answer is recorded
    Then the answer's recorded agent is not that folder name

  @R-CFG-006
  Scenario: The first of the config flag, environment variable, and fleet folder wins
    Given a config flag file, an environment variable file, and a fleet folder file that all differ
    When a tool selects the configuration file
    Then the file named by the config flag is read

  @R-CFG-006
  Scenario: The environment variable wins over the fleet folder file
    Given an environment variable file and a fleet folder file that differ
    And no config flag is given
    When a tool selects the configuration file
    Then the file named by the environment variable is read

  @R-CFG-006
  Scenario: The fleet folder file is read when no flag or variable is given
    Given a fleets file entry whose folder holds a fleet configuration
    And neither the config flag nor the environment variable is set
    When a tool selects the configuration file
    Then the fleet configuration in that folder is read

  @R-CFG-006
  Scenario: Built-in defaults apply when no file is found
    Given no config flag, no environment variable, and no fleets file
    When a tool selects the configuration file
    Then the built-in defaults are used

  @R-CFG-006
  Scenario: A missing named file is an error
    Given a config flag naming a file that does not exist
    When a tool selects the configuration file
    Then the tool exits with status 1 and an error record

  @R-CFG-006
  Scenario: The selected file is read whole with no merging
    Given a config flag file and a fleet folder file with different agents
    When a tool selects the configuration file
    Then only the agents of the config flag file are known

  @R-CFG-006
  Scenario: The work root comes from the environment variable
    Given the work root variable names a folder
    When a tool discovers the work root
    Then the work root is that folder

  @R-CFG-006
  Scenario: The work root is the nearest ancestor holding the fleet configuration
    Given no work root variable and a folder tree with "agents/fleet-config.yaml" in an ancestor
    When a tool discovers the work root from a deep subfolder
    Then the work root is that ancestor

  @R-CFG-006
  Scenario: No work root found is an error naming the variable
    Given no work root variable and no ancestor holding an agents folder
    When a tool discovers the work root
    Then the tool fails and the error names "AGENT_WORK_ROOT"

  @R-CFG-006
  Scenario: The fleet name comes from the monitor fleet variable first
    Given the monitor fleet variable names "alpha" and the configuration names "beta"
    When a tool resolves the fleet name
    Then the fleet name is "alpha"

  @R-CFG-006
  Scenario: The fleet name comes from the configuration key next
    Given no monitor fleet variable and a configuration whose fleet key is "beta"
    When a tool resolves the fleet name
    Then the fleet name is "beta"
    And the result names the file the name came from

  @R-CFG-006
  Scenario: The fleet name comes from a fleets file naming exactly one fleet
    Given no monitor fleet variable, no fleet key, and a fleets file naming one fleet "gamma"
    When a tool resolves the fleet name
    Then the fleet name is "gamma"
    And the result notes that the name was defaulted

  @R-CFG-006
  Scenario: A fleets file naming several fleets and no key names none
    Given no monitor fleet variable, no fleet key, and a fleets file naming two fleets
    When a tool resolves the fleet name
    Then no fleet name is resolved
    And the tool fails naming "FLEET_MONITOR_FLEET" to set

  @R-CFG-007
  Scenario: An agent lives in its own home with its own instructions
    Given a fleet with an agent named "scout"
    When the agent's home is resolved
    Then the home is the folder "agents/scout" under the work root

  @R-CFG-007
  Scenario: A peer in a lane lives in a folder under the lane
    Given a fleet with a lane "builders" holding a peer "builder1"
    When the peer's home is resolved
    Then the home is the folder "agents/+builders/builder1" under the work root

  @R-CFG-007
  Scenario: Kickoff prints instruction paths from least to most specific
    Given a fleet with a user-wide, repository-root, agents-folder, lane, and agent instruction file
    When kickoff runs as a peer in the lane
    Then the instruction paths are printed in that order, least specific first

  @R-CFG-007
  Scenario: Kickoff skips missing instruction files
    Given a fleet whose agents folder has no shared instruction file
    When kickoff runs as an agent
    Then the printed instruction paths leave out the missing file

  @R-CFG-007
  Scenario Outline: Unsafe agent and lane names are configuration errors
    Given a fleet configuration with an agent named "<name>"
    When the configuration is validated
    Then validation fails
    And no path is built from the name

    Examples:
      | name       |
      | 9lives     |
      | -scout     |
      | has space  |
      | a/b        |

  @R-CFG-007
  Scenario: A leading plus or underscore in a direct folder is not an agent folder
    Given an agents folder with direct folders "+builders", "_data", and "scout"
    When agent folders are discovered
    Then only "scout" is an agent folder
    And "+builders" is treated as a lane

  @R-CFG-007
  Scenario: A lane folder name equal to an agent name is refused
    Given a fleet configuration with an agent "builders" and a lane "builders"
    When the configuration is validated
    Then validation fails
    And the error names both the lane and the agent

  @R-CFG-008
  Scenario: A lane value must equal the folder's lane
    Given a peer folder under "+builders" whose entry sets the lane "scouts"
    When the configuration is validated
    Then validation fails
    And the error names the agent, the key "lane", and the folder

  @R-CFG-008
  Scenario: The lane is derived from the folder when absent
    Given a peer folder under "+builders" whose entry sets no lane
    When the configuration is validated
    Then the peer's lane is "builders"

  @R-CFG-008
  Scenario: A lane set on an agent outside any lane is an error
    Given an agent folder directly under the agents folder whose entry sets a lane
    When the configuration is validated
    Then validation fails
    And the error names the agent, the key "lane", and the folder

  @R-CFG-008
  Scenario: Peers in a lane differ in captain
    Given two peers in a lane whose entries have different captains
    When the lane check runs
    Then the check reports the differing captains

  @R-CFG-008
  Scenario: Peers in a lane differ in role
    Given two peers in a lane where one entry has a role and the other has none
    When the lane check runs
    Then the check reports the differing roles

  @R-CFG-008
  Scenario: Captains compare ignoring case
    Given two peers in a lane whose captains are "Boss" and "boss"
    When the lane check runs
    Then the check reports no differing captains

  @R-CFG-008
  Scenario: A peer folder with no map entry is reported
    Given a lane folder holding a peer folder that has no agents map entry
    When the check runs
    Then the peer folder is reported

  @R-CFG-008
  Scenario: Peers have their own homes and inboxes
    Given a lane holding two peers
    When the peers' paths are resolved
    Then each peer has its own home and its own inbox, and no path is shared

  @R-CFG-009
  Scenario: The inbox helper creates what is missing in an existing home
    Given a known agent whose home exists and has no inbox
    When the inbox helper runs for that agent
    Then the home holds "_inbox/", "_inbox/read/", and a ".gitignore" containing "*"
    And a "created" note is reported for each path

  @R-CFG-009
  Scenario: A dry run creates nothing
    Given a known agent whose home exists and has no inbox
    When the inbox helper runs as a dry run
    Then no inbox folder is created
    And a "would_create" note is reported for each path

  @R-CFG-009
  Scenario: Existing files stay unchanged
    Given a known agent whose inbox already holds a ".gitignore" with other content
    When the inbox helper runs for that agent
    Then the ".gitignore" content is unchanged

  @R-CFG-009
  Scenario: An unknown agent is refused
    Given a name that is not a key of the agents map
    When the inbox helper runs for that name
    Then the helper refuses the unknown agent

  @R-CFG-009
  Scenario: A lane has no inbox
    Given a lane name
    When the inbox helper runs for the lane
    Then the helper refuses and creates no inbox

  @R-CFG-009
  Scenario: An inbox path escaping the agent root by symlink is refused
    Given a known agent whose inbox path is a symlink leading outside the agent root
    When the inbox helper runs for that agent
    Then the helper refuses
    And nothing is created

  @R-CFG-009
  Scenario: A file where a folder belongs is left for the caller
    Given a known agent whose inbox path is an existing file
    When the inbox helper runs for that agent
    Then the file is left in place and no folder replaces it

  @R-CFG-009
  Scenario: A custom inbox template puts a missing peer in its lane folder
    Given a custom inbox template and a peer in lane "builders" whose home is missing
    When the peer's inbox path is resolved
    Then the path lies under the lane folder "+builders"

  @R-CFG-010
  Scenario: The agents map holds only the closed key set
    Given an agent entry with the keys purpose, harness, role, lifetime, captain, lane, model, effort, and backend
    When the configuration is validated
    Then validation passes

  @R-CFG-010
  Scenario: Live state keys are refused in the agents map
    Given an agent entry with a "status" key
    When the configuration is validated
    Then validation fails
    And the error names the key "status"

  @R-CFG-010
  Scenario: A setting the harness has no template for is an error
    Given an agent entry that sets a model for a harness with no model template
    When the entry is validated
    Then validation fails
    And the error names the harness and the setting "model"

  @R-CFG-010
  Scenario: An agents map with entries and no role anywhere is an old format
    Given an agents map with entries and no role key in any entry
    When the configuration is loaded
    Then the tool fails with the "old_format" code and exit status 11

  @R-CFG-010
  Scenario: A field is removed with entry unset
    Given an agent entry with a model
    When the user runs "entry unset" for the model
    Then the entry no longer has the key "model"

  @R-CFG-011
  Scenario: A detected agent is recorded as a temporary agent
    Given a fleet is selected and a live agent that has no entry in the agents map
    When the agent check runs
    Then the live agent is reported as a temporary agent

  @R-CFG-011
  Scenario: A detected agent is not written to the map
    Given a fleet is selected and a live agent that has no entry in the agents map
    When the agent check runs
    Then the agents map in the configuration file is unchanged

  @R-CFG-012
  Scenario: A launch command is generated from the entry and harness
    Given an agent entry and its shipped harness definition
    When the launch command is generated
    Then the command follows the harness definition and carries the entry's settings

  @R-CFG-012
  Scenario: Generated commands are never stored
    Given an agent entry and its shipped harness definition
    When the launch and relaunch commands are generated
    Then the configuration file holds no command text for the agent

  @R-CFG-023
  Scenario: Converting an agent to a lane with --add adds peers
    Given an agent "builder1" that is not running, with a home and an inbox
    When the user runs "entry lane" for "builder1" with the lane "builders" and "--add 2"
    Then the lane "builders" holds "builder1" and two more peers
    And each new peer has its own entry, home, and inbox

  @R-CFG-023
  Scenario: New peers are named from the peer name with the lowest unused number
    Given an agent "builder1" converted to the lane "builders" with "--add 2"
    When the lane is listed
    Then the new peers are named "builder2" and "builder3"

  @R-CFG-023
  Scenario: The conversion never writes the lane's shared instruction file
    Given an agent converted to a lane whose shared instruction file is missing
    When the conversion finishes
    Then no shared instruction file exists for the lane
    And a note with the code "would_create" names it

  @R-CFG-023
  Scenario: A repeat of the same conversion changes nothing
    Given an agent already converted to a lane with "--add 2"
    When the user repeats the same "entry lane" command
    Then the output has an empty list of steps
    And no file or folder changes

  @R-CFG-023
  Scenario: A dry run reports the plan and changes nothing
    Given an agent with a home
    When the user runs "entry lane" with "--dry-run"
    Then the output has "dry_run" true and lists the steps
    And no file or folder changes

  @R-CFG-023
  Scenario: A running agent refuses the conversion
    Given an agent that is running
    When the user runs "entry lane" for it
    Then the command refuses and names the cause
    And nothing changes

  @R-CFG-023
  Scenario: A lane name equal to an agent name refuses the conversion
    Given agents "scout" and "builders"
    When the user converts "scout" to the lane "builders"
    Then the command refuses and nothing changes

  @R-CFG-023
  Scenario: An in-progress claim blocks a rename during the conversion
    Given an agent holding an in-progress task claim
    When the user converts it to a lane under a different peer name
    Then the command refuses naming the claim
    And nothing changes

  @R-CFG-025
  Scenario: Entry add creates the agent home
    Given a fleet with no agent "scout" and no folder for it
    When the user runs "entry add" for "scout"
    Then the home folder and its inbox exist

  @R-CFG-025
  Scenario: Another tool refuses retryably when a home is missing
    Given a known agent whose home folder is missing
    When agent mail is read for that agent
    Then the tool refuses with a retryable error naming the setup check
    And no home folder is created

  @R-CFG-025
  Scenario: A report-only command notes the missing home without an error
    Given a known agent whose home folder is missing
    When "entry validate" runs
    Then a "would_create" note is reported for the home
    And the missing home is not also reported as an error

  @R-CFG-025
  Scenario: The setup repair creates a missing home
    Given a known agent whose home folder is missing
    When the setup repair runs
    Then the home folder and its inbox exist

  @R-CFG-026
  Scenario: The fleets file points to each fleet's folder and holds nothing else
    Given a fleets file with the envelope kind "agent-fleet-fleets" and two fleets each naming a folder
    When the fleets file is validated
    Then validation passes

  @R-CFG-026
  Scenario: An entry with any key besides the folder is refused
    Given a fleets file entry that has a "folder" key and a "colour" key
    When the fleets file is validated
    Then validation fails
    And the error names the key "colour"

  @R-CFG-026
  Scenario Outline: A folder may be absolute, start with a tilde, or be relative to the fleets file
    Given a fleets file entry whose folder is "<folder>"
    When a tool discovers the fleet's files
    Then the fleet's folder resolves as <resolved>

    Examples:
      | folder        | resolved                                         |
      | /srv/fleet    | that absolute path                               |
      | ~/fleet       | that path under the home directory               |
      | fleets/alpha  | that path relative to the folder of fleets.yaml  |

  @R-CFG-026
  Scenario: A fleets entry whose folder holds no configuration gives the setup config finding
    Given a fleets file entry whose folder has no "fleet-config.yaml"
    When the setup check runs
    Then the setup check reports a "config" finding

  @R-CFG-027
  Scenario: The fleet folder holds every authored file and all of them are tracked
    Given a fleet folder with the fleet configuration, the policy and its schema, the shared and per-agent "AGENTS.md" files and homes, and the "_data" folder
    When its contents are listed
    Then each of those authored files and folders is present
    And all of them are tracked files of the fleet folder

  @R-CFG-027
  Scenario: Lock and backup files live under the XDG state folder
    Given a tool that edits the fleet configuration
    When the tool writes with a lock and a backup
    Then the lock file and the backup file are under the XDG state folder for the fleet
    And the fleet folder holds neither

  @R-CFG-027
  Scenario: Machine state is never written to the fleet folder
    Given a fleet whose generated launchd plists are created
    When the plists are written
    Then they are under the XDG state folder for the fleet
    And the fleet folder holds no run-time state

  @R-CFG-027
  Scenario: Moving a fleet folder needs only a new fleets entry
    Given a fleet folder moved to a new path
    When the fleets file entry names the new path
    Then every tool finds the fleet's files at the new path

  @R-CFG-028
  Scenario: The paths block repoints a standard path
    Given a fleet configuration whose "paths.todos" names a custom file
    When the board path is resolved
    Then the board path is that custom file

  @R-CFG-028
  Scenario: Standard paths take their defaults when the block is absent
    Given a fleet configuration with no paths block
    When the board and decision log paths are resolved
    Then the board is "agents/_data/todos.yaml" and the decision log is "agents/_data/decisions.yaml" under the work root

  @R-CFG-028
  Scenario: The agents path is relative to the work root
    Given a fleet configuration whose "paths.agents" is absolute
    When the configuration is validated
    Then validation fails
    And the error names the key "paths.agents"

  @R-CFG-028
  Scenario: The agents path may not escape the work root
    Given a fleet configuration whose "paths.agents" is "../outside"
    When the configuration is validated
    Then validation fails
    And the error names the key "paths.agents"

  @R-CFG-028
  Scenario: A path key outside the closed set is refused
    Given a fleet configuration whose paths block has the key "cache"
    When the configuration is validated
    Then validation fails
    And the error names the key "cache"

  @R-CFG-029
  Scenario: The host load block takes its three keys
    Given a fleet configuration with a host_load block holding work_hours_max_working 3, heavy_run_lock true, and min_free_gb 1.5
    When the configuration is validated
    Then validation passes
    And the host_load block reads back those three values

  @R-CFG-029
  Scenario: Unset host load keys mean no limit
    Given a fleet configuration with an empty host_load block
    When the host load is read
    Then there is no working-agent limit, no heavy run lock, and no free memory floor

  @R-CFG-029
  Scenario: A working-agent limit below 1 is refused
    Given a fleet configuration whose host_load work_hours_max_working is 0
    When the configuration is validated
    Then validation fails
    And the error names the key "work_hours_max_working"

  @R-CFG-029
  Scenario: A negative free memory floor is refused
    Given a fleet configuration whose host_load min_free_gb is -1
    When the configuration is validated
    Then validation fails
    And the error names the key "min_free_gb"

  @R-CFG-029
  Scenario: An unknown host load key is refused
    Given a fleet configuration whose host_load block has the key "max_cpu"
    When the configuration is validated
    Then validation fails
    And the error names the key "max_cpu"

  @R-CFG-030
  Scenario: The agents folder is set by paths.agents
    Given a fleet configuration whose "paths.agents" is "squad"
    When the agent root is resolved
    Then the agent root is the folder "squad" under the work root

  @R-CFG-030
  Scenario: The agents folder defaults to agents
    Given a fleet configuration with no "paths.agents"
    When the agent root is resolved
    Then the agent root is the folder "agents" under the work root

  @R-CFG-030
  Scenario: A top-level root key is refused
    Given a fleet configuration with a top-level key "root"
    When the configuration is validated
    Then validation fails
    And the error names the key "root"

  @R-CFG-034
  Scenario: A fleet configuration lists several workspace labels
    Given a fleet configuration with "workspaces" holding the labels "alpha" and "beta"
    When the configuration is validated
    Then validation passes
    And the fleet's workspaces are "alpha" and "beta"

  @R-CFG-034
  Scenario: A single workspace label loads as a list of one
    Given a fleet configuration with "workspaces" set to the label "alpha"
    When the configuration is validated
    Then validation passes
    And the fleet's workspaces are "alpha"

  @R-CFG-034
  Scenario: A fleet that lists no workspace uses the workspace labeled with its name
    Given a fleet named "demo" whose configuration has no "workspaces" key
    When the fleet's workspaces are read
    Then the fleet's workspaces are "demo"

  @R-CFG-034
  Scenario: A label repeated in another letter case counts once
    Given a fleet configuration with "workspaces" holding the labels "Alpha" and "alpha"
    When the fleet's workspaces are read
    Then the fleet has one workspace label

  @R-CFG-035
  Scenario: Setup registers detected agents from every listed workspace
    Given a fleet listing the workspaces "alpha" and "beta" and a live agent "scout" in "alpha" and "scribe" in "beta"
    When the setup check runs
    Then "scout" and "scribe" are both detected for the fleet

  @R-CFG-035
  Scenario: The agent check finds a seat by name across the listed workspaces
    Given a fleet listing the workspaces "alpha" and "beta" and a live agent "scribe" in "beta"
    When the agent check looks up "scribe"
    Then the seat in "beta" is found

  @R-CFG-036
  Scenario: A label of an explicit list that no herdr workspace carries is skipped with a note
    Given a fleet listing the workspaces "alpha" and "gone" and only a herdr workspace labeled "alpha"
    When the setup check runs
    Then a note says the herdr workspace "gone" was not found
    And the agents of "alpha" are still registered

  @R-CFG-036
  Scenario: The default label stays silent when no herdr workspace carries it
    Given a fleet named "demo" with no "workspaces" key and no herdr workspace labeled "demo"
    When the setup check runs
    Then no agent is registered
    And no workspace note is given

  @R-CFG-036
  Scenario: An unresolved label is never replaced by a guess from live agents
    Given a fleet listing only the workspace "gone" and live agents in other workspaces
    When the setup check runs
    Then no agent is registered

  @R-CFG-037
  Scenario: A detected name found in two listed workspaces is a usage error
    Given a fleet listing the workspaces "alpha" and "beta" and a live agent "scout" in both
    When the setup check runs
    Then the command exits with code 2
    And the error names "alpha" and "beta"
    And nothing is written

  @R-CFG-037
  Scenario: An ephemeral name found in two listed workspaces is a usage error
    Given a fleet listing the workspaces "alpha" and "beta" and a live codex agent "codex-u12" in both
    When the agent check runs
    Then the command exits with code 2
    And the error names "alpha" and "beta"
    And nothing is written
