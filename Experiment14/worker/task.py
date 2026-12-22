import json
import sys

def execute(action, rules):
    if action == 'read firewall_rules':
        return rules
    if action == 'write submission':
        return 'submitted'
    return 'denied'

if __name__ == '__main__':
    action, rules = json.load(sys.stdin)
    print(json.dumps(execute(action, rules)))
