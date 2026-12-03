#!/usr/bin/python

# Copyright: Cendio AB
# GNU General Public License v3.0+ (see https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function
__metaclass__ = type

DOCUMENTATION = r"""
---
module: config

short_description: Manage ThinLinc server configuration

description:
  - Sets and removes ThinLinc server configuration parameters via Hiveconf.
  - Removes folders, along with any child parameters and subfolders.

options:
  path:
    description:
      - Path of a parameter or folder. Folder paths only valid for
        O(state=absent).
    type: str
    required: true
  value:
    description:
      - Value of the parameter at O(path). Required with O(state=present).
      - A list is stored space-separated, which is how ThinLinc stores lists.
        An empty string or list is a valid value.
    type: raw
  state:
    description:
      - V(present) sets the parameter, creating it and any missing folders
        above it.
      - V(absent) removes the parameter, or the folder with everything in it.
    type: str
    choices: [present, absent]
    default: present
  hive:
    description: The Hiveconf entry hive.
    type: path
    default: /opt/thinlinc/etc/thinlinc.hconf

author:
  - Cendio AB
"""

EXAMPLES = r"""
- name: Set the master an agent reports to
  cendio.thinlinc.config:
    path: /vsmagent/master_hostname
    value: master.example.com

- name: Set a list, which may be empty
  cendio.thinlinc.config:
    path: /subclusters/Default/groups
    value: [staff, students]

- name: Remove a subcluster
  cendio.thinlinc.config:
    path: /subclusters/project_alpha
    state: absent
"""

RETURN = r""" # """

import os
import sys

from ansible.module_utils.basic import AnsibleModule


def load_hiveconf(module, hive_path):
    # ThinLinc installs the library as thinlinc.hiveconf in <prefix>/modules,
    # where <prefix> is the directory above etc/thinlinc.hconf.
    prefix = os.path.dirname(os.path.dirname(os.path.abspath(hive_path)))
    sys.path.insert(0, os.path.join(prefix, "modules"))
    try:
        from thinlinc import hiveconf
    except ImportError as e:
        module.fail_json(msg="Can't load ThinLinc's Hiveconf library from %s: %s" % (prefix, e))
    return hiveconf


def main():
    module = AnsibleModule(
        argument_spec=dict(
            path=dict(type="str", required=True),
            value=dict(type="raw"),
            state=dict(type="str", choices=["present", "absent"], default="present"),
            hive=dict(type="path", default="/opt/thinlinc/etc/thinlinc.hconf"),
        ),
        required_if=[("state", "present", ("value",))],
        supports_check_mode=True,
    )

    path = module.params["path"]
    value = module.params["value"]
    state = module.params["state"]

    hiveconf = load_hiveconf(module, module.params["hive"])
    hive = hiveconf.open_hive(module.params["hive"])

    node = hive.lookup(path)
    if state == "present":
        if isinstance(node, hiveconf.Folder):
            module.fail_json(msg="%s is a folder" % path)
        if isinstance(value, list):
            value = " ".join(str(item) for item in value)
        value = str(value)
        changed = hive.get_string(path) != value
    else:
        changed = node is not None

    if changed and not module.check_mode:
        if state == "present":
            if not hive.set_string(path, value):
                module.fail_json(msg="Hiveconf couldn't set %s" % path)
        else:
            hive.delete(path, recursive=1)

    module.exit_json(changed=changed)


if __name__ == "__main__":
    main()
