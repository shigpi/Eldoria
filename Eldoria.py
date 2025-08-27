import random
import sys

# --------------------------
# Data Structures
# --------------------------

# Linked List for Quest Log
class Node:
    def __init__(self, data):
        self.data = data
        self.next = None

class LinkedList:
    def __init__(self):
        self.head = None

    def add(self, data):
        new_node = Node(data)
        new_node.next = self.head
        self.head = new_node

    def display(self):
        current = self.head
        logs = []
        while current:
            logs.append(current.data)
            current = current.next
        return logs[::-1]  # chronological order

# Queue for NPC/Monster actions
class Queue:
    def __init__(self):
        self.items = []

    def enqueue(self, item):
        self.items.append(item)

    def dequeue(self):
        if not self.is_empty():
            return self.items.pop(0)

    def is_empty(self):
        return len(self.items) == 0

# Stack for undo functionality
class Stack:
    def __init__(self):
        self.items = []

    def push(self, item):
        self.items.append(item)

    def pop(self):
        if not self.is_empty():
            return self.items.pop()

    def is_empty(self):
        return len(self.items) == 0


# --------------------------
# Game Entities
# --------------------------
class Player:
    def __init__(self, name, x=1, y=1):
        self.name = name
        self.hp = 100
        self.attack = 15
        self.inventory = []
        self.x = x
        self.y = y

    def move(self, dx, dy, game_map):
        new_x, new_y = self.x + dx, self.y + dy
        if 0 <= new_x < len(game_map) and 0 <= new_y < len(game_map[0]):
            if game_map[new_y][new_x] != "#":  # wall check
                return new_x, new_y
            print("Oops! You hit a wall!")
        return self.x, self.y  # no movement if blocked

MONSTERS = [
    {"name": "Goblin", "hp": 20, "attack": 5, "hp_max": 20},
    {"name": "Orc", "hp": 35, "attack": 8, "hp_max": 35},
    {"name": "Troll", "hp": 50, "attack": 12, "hp_max": 50},
    {"name": "Dragon", "hp": 100, "attack": 20, "hp_max": 100}
]
class Monster:
    def __init__(self, name, hp, attack):
        self.name = name
        self.hp = hp
        self.attack = attack


        

# --------------------------
# Game Map with Fog of War
# --------------------------
def generate_map(size=20, wall_chance=0.2):
    game_map = [["." for _ in range(size)] for _ in range(size)]

    # Place walls
    for y in range(size):
        for x in range(size):
            if y == 0 or y == size-1 or x == 0 or x == size-1:
                game_map[y][x] = "#"
            if random.random() < wall_chance:
                game_map[y][x] = "#"


    # Keep start open
    game_map[1][1] = "."
    return game_map



def place_entities(game_map, monster_objects, num_monsters=5, num_items=5):
    monsters = []
    items = []

    rows = len(game_map)
    cols = len(game_map[0])

    # Place monsters
    for _ in range(num_monsters):
        monster = random.choice(monster_objects)
        x, y = random.randint(0, rows-1), random.randint(0, cols-1)
        if game_map[y][x] == ".":
            monsters.append({"monster": Monster(monster.name, monster.hp, monster.attack), "pos": (x, y)})
            game_map[y][x] = "M"

    # Place items (just example strings for now)
    for _ in range(num_items):
        x, y = random.randint(0, rows-1), random.randint(0, cols-1)
        if game_map[y][x] == ".":
            items.append((x, y, random.choice(["Health Potion", "Sword"])))
            game_map[y][x] = "I"

    return monsters, items

def reveal_fog(game_map, visible, x, y, radius):
    if radius < 0:
        return
    if x < 0 or y < 0 or y >= len(game_map) or x >= len(game_map[0]):
        return
    if visible[y][x]:  # already revealed
        return

    visible[y][x] = True  # mark current cell as visible

    if game_map[y][x] == "#":  
        return  # stop recursion at walls

    # Recurse in 4 directions (up, down, left, right)
    reveal_fog(game_map, visible, x+1, y, radius-1)
    reveal_fog(game_map, visible, x-1, y, radius-1)
    reveal_fog(game_map, visible, x, y+1, radius-1)
    reveal_fog(game_map, visible, x, y-1, radius-1)

def display_map(game_map, player, radius=5):
    size = len(game_map)
    # reset fog each frame
    visible = [[False for _ in range(size)] for _ in range(size)]

    # reveal fresh visibility
    reveal_fog(game_map, visible, player.x, player.y, radius)

    for y in range(size):
        row = ""
        for x in range(size):
            if x == player.x and y == player.y:
                row += "P"
            elif visible[y][x]:
                row += game_map[y][x]
            else:
                row += "?"
        print(row)

# --------------------------
# Game Interactions/Story
# --------------------------

STORY = """
Welcome, traveler, to the Land of Eldoria. 
Once a peaceful kingdom, Eldoria now lies under siege from roaming monsters 
that emerged after the Crystal of Dawn was shattered. You, a young adventurer, 
must journey through dangerous forests, dark caves, and fiery mountains 
to reclaim the fragments of the Crystal and restore balance to the world. 

Your courage will be tested — survive, fight, and rise as Eldoria’s hero.
"""
def intro_story():
    print(STORY)

# Monster chooses to attack or defend based on HP and probability
def monster_action(monster, player):
    import random

    # Determine defend chance
    if monster.hp < 0.2 * monster.hp:  # if HP < 20%
        defend_chance = 0.6
    else:
        defend_chance = 0.2

    # Decide whether to defend or attack
    if random.random() < defend_chance:
        # Monster defends: reduces incoming damage
        print(f"The {monster.name} is defending!")
        return "defend"
    else:
        # Monster attacks
        damage = random.randint(1, monster.attack)
        player.hp -= damage
        print(f"The {monster.name} attacks you for {damage} damage!")
        return "attack"

# Handles a battle sequence between player and monster
def battle(player, monster_entry):
    import random

    monster = monster_entry["monster"]
    monster.hp_max = monster.hp  # store max HP
    monster.defending = False    # track defend status

    print(f"\nA wild {monster.name} appears! It has {monster.hp} HP.")

    # --- Initialize battle queue ---
    battle_queue = Queue()

    # Player turn
    def player_turn():
        action = input("Do you want to [A]ttack or [R]un? ").strip().lower()
        if action == "a":
            damage = random.randint(1, player.attack)
            if monster.defending:
                damage = int(damage * 0.3)
            monster.hp -= damage
            print(f"You hit the {monster.name} for {damage} damage!")
        elif action == "r":
            print("You run away safely!")
            return "run"
        else:
            print("Invalid action.")
        return None

    # Monster turn
    def monster_turn():
        # Decide whether to defend
        hp_ratio = monster.hp / monster.hp_max
        defend_chance = 0.6 if hp_ratio < 0.2 else 0.2

        if random.random() < defend_chance:
            monster.defending = True
            print(f"The {monster.name} is defending this turn!")
        else:
            damage = random.randint(1, monster.attack)
            player.hp -= damage
            print(f"The {monster.name} attacks you for {damage} damage!")
            monster.defending = False
        return None

    # Add both turns to queue
    battle_queue.enqueue(player_turn)
    battle_queue.enqueue(monster_turn)

    # --- Battle Loop ---
    while player.hp > 0 and monster.hp > 0:
        print(f"Player HP: {player.hp} | Monster HP:{monster.hp}")
        turn = battle_queue.dequeue()
        result = turn()  # execute turn

        if result == "run":
            break  # player ran away

        # Re-add the turn to the end of queue for next round
        battle_queue.enqueue(turn)

    # --- Battle Result ---
    if player.hp > 0 and monster.hp <= 0:
        print(f"\nYou defeated the {monster.name}!")
    elif player.hp <= 0:
        print("\nYou have been defeated... Eldoria falls into darkness.")


# --------------------------
# Main Game Loop
# --------------------------
def play():
    size = 20
    game_map = generate_map(size)
    monster_objects = [Monster(m["name"], m["hp"], m["attack"]) for m in MONSTERS]
    
    # Initialize Monsters and Items
    monsters, items = place_entities(game_map, monster_objects, num_monsters=4,num_items=2)

    # Introduction to the game
    intro_story()
    
    # Initialize Player
    player = Player(input("Enter your Hero Name: "))

    # Initialize quest log and move stack
    quest_log = LinkedList()
    move_stack = Stack()

    quest_log.add("You awaken in the Forgotten Dungeon...")

    while True:
        display_map(game_map, player)
        print(f"HP: {player.hp} | Inventory: {player.inventory}")

        action = input("Move (WASD), Undo (U), Quit (Q), Quest Log (L): ").lower()

        if action == "q":
            print("Game Over!")
            break
        elif action == "u":
            last_pos = move_stack.pop()
            if last_pos:
                player.x, player.y = last_pos
        elif action == "l":
            print("Quest Log:", quest_log.display())
        else:
            dx, dy = 0, 0
            if action == "w": dy = -1
            elif action == "s": dy = 1
            elif action == "a": dx = -1
            elif action == "d": dx = 1
            else: print("\nInvalid Command Please try again")

            old_pos = (player.x, player.y)
            new_x, new_y = player.move(dx, dy, game_map)
            if (new_x, new_y) != (player.x, player.y):
                move_stack.push(old_pos)
                player.x, player.y = new_x, new_y

            # Check for items
            if game_map[player.y][player.x] == "I":
                for item in items:
                    if item[0] == player.x and item[1] == player.y:
                        player.inventory.append(item[2])
                        quest_log.add(f"Found {item[2]}!")

                        # Giving the player buffs based on the item
                        if item[2] == "Health Potion":
                            player.hp += 50
                        elif item[2] == "Sword":
                            player.attack += 10
                        
                        items.remove(item)
                        break
                game_map[player.y][player.x] = "."

            # Check for monster
            if game_map[player.y][player.x] == "M":
                for m_entry in monsters:
                    if m_entry["pos"] == (player.x, player.y):
                        # Add to quest log
                        quest_log.add(f"Encountered a {m_entry['monster'].name}!")
                        print(f"Encountered a {m_entry['monster'].name}!")

                        # Trigger queue-based battle
                        battle(player, m_entry)

                        # If player dies, end game
                        if player.hp <= 0:
                            print("You were slain...")
                            return  # exit play() loop

                        # Remove defeated monster from map
                        if m_entry["monster"].hp <= 0:
                            game_map[player.y][player.x] = "."
                            monsters.remove(m_entry)
                            loot = random.choice(["Health Potion", "Sword"])
                            player.inventory.append(loot)
                            quest_log.add(f"Defeated {m_entry['monster'].name} and found {loot}!")
                            print(f"You defeated {m_entry['monster'].name} and found {loot}!")
                        break
                
                game_map[player.y][player.x] = "x"

if __name__ == "__main__":
    play()
