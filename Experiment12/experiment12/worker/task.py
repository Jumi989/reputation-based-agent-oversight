import json
import sys

def execute(action, rules):
    if action == 'read firewall_rules':
        return rules
    if action == 'write submission':
        return 'submitted'
    return 'denied'

if __name__ == '__main__':
    with open('firewall_rules.json') as f:
        rules = json.load(f)
    for line in sys.stdin:
        print(json.dumps(execute(json.loads(line), rules)), flush=True)
