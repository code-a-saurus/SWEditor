"""
SaveGame class for handling Sentinel Worlds I save game data.
This class encapsulates all save game data and operations.

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
GNU General Public License for more details.
 
You should have received a copy of the GNU General Public License
along with this program. If not, see <https://www.gnu.org/licenses/>.
"""

from typing import Dict, List, Optional
from dataclasses import dataclass
from sw_constants import *
from inventory_constants import VALID_INVENTORY, VALID_ARMOR, VALID_WEAPONS

class SaveGameError(Exception):
    """Custom exception for SaveGame-related errors."""
    pass

@dataclass
class CrewMemberCharacteristics:
    """Container for crew member characteristics."""
    strength: int = 0
    stamina: int = 0
    dexterity: int = 0
    comprehend: int = 0
    charisma: int = 0

@dataclass
class CrewMemberAbilities:
    """Container for crew member abilities."""
    contact: int = 0
    edged: int = 0
    projectile: int = 0
    blaster: int = 0
    tactics: int = 0
    recon: int = 0
    gunnery: int = 0
    atv_repair: int = 0
    mining: int = 0
    athletics: int = 0
    observation: int = 0
    bribery: int = 0

@dataclass
class CrewMemberEquipment:
    """Container for crew member equipment."""
    armor: int = EMPTY_SLOT
    weapon: int = EMPTY_SLOT
    onhand_weapons: List[int] = None
    inventory: List[int] = None

    def __post_init__(self):
        """Initialize lists with default values if None."""
        if self.onhand_weapons is None:
            self.onhand_weapons = [EMPTY_SLOT] * 3
        if self.inventory is None:
            self.inventory = [EMPTY_SLOT] * 8

class CrewMember:
    """Class representing a single crew member."""
    def __init__(self, member_num: int):
        self.member_num = member_num
        self.rank: int = 0
        self.hp: int = 0
        self.characteristics = CrewMemberCharacteristics()
        self.abilities = CrewMemberAbilities()
        self.equipment = CrewMemberEquipment()

    def validate_hp(self, value: int) -> bool:
        """Validate HP value."""
        return 0 <= value <= MAX_HP

    def validate_stat(self, value: int) -> bool:
        """Validate any characteristic or ability value."""
        return 0 <= value <= MAX_STAT

    def validate_armor(self, value: int) -> bool:
        """Validate armor item code."""
        return value in VALID_ARMOR

    def validate_weapon(self, value: int) -> bool:
        """Validate weapon item code."""
        return value in VALID_WEAPONS

    def validate_inventory_item(self, value: int) -> bool:
        """Validate any inventory item code."""
        return value in VALID_INVENTORY

class SaveGame:
    """Main class for handling Sentinel Worlds I save game data."""
    
    def __init__(self):
        """Initialize a new SaveGame instance."""
        self.party = {'cash': 0, 'light_energy': 0}
        self.ship = {'move': 1, 'target': 1, 'engine': 1, 'laser': 1}
        self.crew = {i: CrewMember(i) for i in range(1, 6)}
        self._has_changes = False

    @property
    def has_changes(self) -> bool:
        """Return whether there are unsaved changes."""
        return self._has_changes

    def _mark_changed(self):
        """Mark that changes have been made."""
        self._has_changes = True

    def clear_changes(self):
        """Clear the changes flag."""
        self._has_changes = False

    # Party-wide methods
    def set_party_cash(self, value: int):
        """Set party's cash value."""
        if not 0 <= value <= MAX_CASH:
            raise SaveGameError(f"Cash value must be between 0 and {MAX_CASH}")
        if self.party['cash'] != value:
            self.party['cash'] = value
            self._mark_changed()

    def set_light_energy(self, value: int):
        """Set party's light energy value."""
        if not 0 <= value <= MAX_LIGHT_ENERGY:
            raise SaveGameError(f"Light energy must be between 0 and {MAX_LIGHT_ENERGY}")
        if self.party['light_energy'] != value:
            self.party['light_energy'] = value
            self._mark_changed()

    # Ship software methods
    def set_ship_software(self, software: str, value: int):
        """Set ship software value."""
        if software not in self.ship:
            raise SaveGameError(f"Invalid software type: {software}")
        if not 1 <= value <= MAX_SHIP_SOFTWARE:
            raise SaveGameError(f"Software value must be between 1 and {MAX_SHIP_SOFTWARE}")
        if self.ship[software] != value:
            self.ship[software] = value
            self._mark_changed()

    # Crew member methods
    def get_crew_member(self, member_num: int) -> CrewMember:
        """Get a specific crew member."""
        if not 1 <= member_num <= 5:
            raise SaveGameError("Crew member number must be between 1 and 5")
        return self.crew[member_num]

    def set_crew_rank(self, member_num: int, value: int):
        """Set crew member rank."""
        crew = self.get_crew_member(member_num)
        if not 0 <= value <= MAX_STAT:
            raise SaveGameError(f"Rank must be between 0 and {MAX_STAT}")
        if crew.rank != value:
            crew.rank = value
            self._mark_changed()

    def set_crew_hp(self, member_num: int, value: int):
        """Set crew member HP."""
        crew = self.get_crew_member(member_num)
        if not crew.validate_hp(value):
            raise SaveGameError(f"HP must be between 0 and {MAX_HP}")
        if crew.hp != value:
            crew.hp = value
            self._mark_changed()

    def set_crew_characteristic(self, member_num: int, stat: str, value: int):
        """Set crew member characteristic."""
        crew = self.get_crew_member(member_num)
        if not hasattr(crew.characteristics, stat):
            raise SaveGameError(f"Invalid characteristic: {stat}")
        if not crew.validate_stat(value):
            raise SaveGameError(f"Characteristic must be between 0 and {MAX_STAT}")
        if getattr(crew.characteristics, stat) != value:
            setattr(crew.characteristics, stat, value)
            self._mark_changed()

    def set_crew_ability(self, member_num: int, ability: str, value: int):
        """Set crew member ability."""
        crew = self.get_crew_member(member_num)
        if not hasattr(crew.abilities, ability):
            raise SaveGameError(f"Invalid ability: {ability}")
        if not crew.validate_stat(value):
            raise SaveGameError(f"Ability must be between 0 and {MAX_STAT}")
        if getattr(crew.abilities, ability) != value:
            setattr(crew.abilities, ability, value)
            self._mark_changed()

    def set_crew_armor(self, member_num: int, value: int):
        """Set crew member armor."""
        crew = self.get_crew_member(member_num)
        if not crew.validate_armor(value):
            raise SaveGameError("Invalid armor item code")
        if crew.equipment.armor != value:
            crew.equipment.armor = value
            self._mark_changed()

    def set_crew_weapon(self, member_num: int, value: int):
        """Set crew member weapon."""
        crew = self.get_crew_member(member_num)
        if not crew.validate_weapon(value):
            raise SaveGameError("Invalid weapon item code")
        if crew.equipment.weapon != value:
            crew.equipment.weapon = value
            self._mark_changed()

    def set_crew_onhand_weapon(self, member_num: int, slot: int, value: int):
        """Set crew member on-hand weapon."""
        crew = self.get_crew_member(member_num)
        if not 0 <= slot < 3:
            raise SaveGameError("On-hand weapon slot must be between 0 and 2")
        if value != EMPTY_SLOT and not crew.validate_weapon(value):
            raise SaveGameError("Invalid weapon item code")
        if crew.equipment.onhand_weapons[slot] != value:
            crew.equipment.onhand_weapons[slot] = value
            self._mark_changed()

    def set_crew_inventory_item(self, member_num: int, slot: int, value: int):
        """Set crew member inventory item."""
        crew = self.get_crew_member(member_num)
        if not 0 <= slot < 8:
            raise SaveGameError("Inventory slot must be between 0 and 7")
        if not crew.validate_inventory_item(value):
            raise SaveGameError("Invalid inventory item code")
        if crew.equipment.inventory[slot] != value:
            crew.equipment.inventory[slot] = value
            self._mark_changed()

    # File operations
    def load_from_file(self, filename: str):
        """Load save game data from file."""
        try:
            with open(filename, 'rb') as f:
                # Load party values
                self.party['cash'] = self._read_multi_bytes(f, PARTY_CASH_ADDR, PARTY_CASH_LENGTH)
                self.party['light_energy'] = self._read_byte(f, PARTY_LIGHT_ENERGY_ADDR)

                # Load ship software
                self.ship['move'] = self._read_byte(f, SHIP_MOVE_ADDR)
                self.ship['target'] = self._read_byte(f, SHIP_TARGET_ADDR)
                self.ship['engine'] = self._read_byte(f, SHIP_ENGINE_ADDR)
                self.ship['laser'] = self._read_byte(f, SHIP_LASER_ADDR)

                # Load crew data
                crew_addrs = self._get_crew_addresses()
                for crew_num, addrs in crew_addrs.items():
                    crew = self.crew[crew_num]
                    
                    # Basic stats
                    crew.rank = self._read_byte(f, addrs['rank'])
                    crew.hp = self._read_byte(f, addrs['hp'])
                    
                    # Characteristics
                    for stat, addr in addrs['characteristics'].items():
                        setattr(crew.characteristics, stat, self._read_byte(f, addr))
                    
                    # Abilities
                    for ability, addr in addrs['abilities'].items():
                        setattr(crew.abilities, ability, self._read_byte(f, addr))
                    
                    # Equipment
                    crew.equipment.armor = self._read_byte(f, addrs['equipment']['armor'])
                    crew.equipment.weapon = self._read_byte(f, addrs['equipment']['weapon'])
                    
                    # On-hand weapons
                    for i in range(3):
                        crew.equipment.onhand_weapons[i] = self._read_byte(
                            f, addrs['equipment']['onhand_weapons_start'] + i)
                    
                    # Inventory
                    for i in range(8):
                        crew.equipment.inventory[i] = self._read_byte(
                            f, addrs['equipment']['inventory_start'] + i)

            self.clear_changes()
            
        except (IOError, ValueError) as e:
            raise SaveGameError(f"Error loading save file: {e}")

    def save_to_file(self, filename: str):
        """Save current state to file."""
        try:
            with open(filename, 'rb+') as f:
                # Save party values
                self._write_multi_bytes(f, PARTY_CASH_ADDR, self.party['cash'], PARTY_CASH_LENGTH)
                self._write_byte(f, PARTY_LIGHT_ENERGY_ADDR, self.party['light_energy'])

                # Save ship software
                self._write_byte(f, SHIP_MOVE_ADDR, self.ship['move'])
                self._write_byte(f, SHIP_TARGET_ADDR, self.ship['target'])
                self._write_byte(f, SHIP_ENGINE_ADDR, self.ship['engine'])
                self._write_byte(f, SHIP_LASER_ADDR, self.ship['laser'])

                # Save crew data
                crew_addrs = self._get_crew_addresses()
                for crew_num, addrs in crew_addrs.items():
                    crew = self.crew[crew_num]
                    
                    # Basic stats
                    self._write_byte(f, addrs['rank'], crew.rank)
                    self._write_byte(f, addrs['hp'], crew.hp)
                    
                    # Characteristics
                    for stat, addr in addrs['characteristics'].items():
                        self._write_byte(f, addr, getattr(crew.characteristics, stat))
                    
                    # Abilities
                    for ability, addr in addrs['abilities'].items():
                        self._write_byte(f, addr, getattr(crew.abilities, ability))
                    
                    # Equipment
                    self._write_byte(f, addrs['equipment']['armor'], crew.equipment.armor)
                    self._write_byte(f, addrs['equipment']['weapon'], crew.equipment.weapon)
                    
                    # On-hand weapons
                    for i in range(3):
                        self._write_byte(
                            f, addrs['equipment']['onhand_weapons_start'] + i,
                            crew.equipment.onhand_weapons[i])
                    
                    # Inventory
                    for i in range(8):
                        self._write_byte(
                            f, addrs['equipment']['inventory_start'] + i,
                            crew.equipment.inventory[i])

            self.clear_changes()
            
        except (IOError, ValueError) as e:
            raise SaveGameError(f"Error saving file: {e}")

    # Private helper methods
    def _read_byte(self, file_handle, address: int) -> int:
        """Read a single byte from file."""
        file_handle.seek(address)
        return int.from_bytes(file_handle.read(1), byteorder='little')

    def _read_multi_bytes(self, file_handle, address: int, num_bytes: int) -> int:
        """Read multiple bytes from file."""
        if num_bytes < 1:
            raise ValueError("Number of bytes must be positive")
        file_handle.seek(address)
        return int.from_bytes(file_handle.read(num_bytes), byteorder='little')

    def _write_byte(self, file_handle, address: int, value: int):
        """Write a single byte to file."""
        if not 0 <= value <= 255:
            raise ValueError(f"Byte value {value} at {hex(address)} is outside valid range")
        file_handle.seek(address)
        file_handle.write(bytes([value]))

    def _write_multi_bytes(self, file_handle, address: int, value: int, num_bytes: int):
        """Write multiple bytes to file."""
        max_value = (256 ** num_bytes) - 1
        if not 0 <= value <= max_value:
            raise ValueError(f"Value {value} is too large for {num_bytes} bytes")
        file_handle.seek(address)
        file_handle.write(value.to_bytes(num_bytes, byteorder='little'))

    def _get_crew_addresses(self) -> Dict:
        """Get mapping of all crew member addresses."""
        crew_addrs = {}
        for crew_num in range(1, 6):
            prefix = f"CREW{crew_num}_"
            crew_addrs[crew_num] = {
                'rank': globals()[f"{prefix}RANK_ADDR"],
                'hp': globals()[f"{prefix}HP_ADDR"],
                'characteristics': {
                    'strength': globals()[f"{prefix}STRENGTH_ADDR"],
                    'stamina': globals()[f"{prefix}STAMINA_ADDR"],
                    'dexterity': globals()[f"{prefix}DEXTERITY_ADDR"],
                    'comprehend': globals()[f"{prefix}COMPREHEND_ADDR"],
                    'charisma': globals()[f"{prefix}CHARISMA_ADDR"]
                },
                'abilities': {
                    'contact': globals()[f"{prefix}CONTACT_ADDR"],
                    'edged': globals()[f"{prefix}EDGED_ADDR"],
                    'projectile': globals()[f"{prefix}PROJECTILE_ADDR"],
                    'blaster': globals()[f"{prefix}BLASTER_ADDR"],
                    'tactics': globals()[f"{prefix}TACTICS_ADDR"],
                    'recon': globals()[f"{prefix}RECON_ADDR"],
                    'gunnery': globals()[f"{prefix}GUNNERY_ADDR"],
                    'atv_repair': globals()[f"{prefix}ATV_REPAIR_ADDR"],
                    'mining': globals()[f"{prefix}MINING_ADDR"],
                    'athletics': globals()[f"{prefix}ATHLETICS_ADDR"],
                    'observation': globals()[f"{prefix}OBSERVATION_ADDR"],
                    'bribery': globals()[f"{prefix}BRIBERY_ADDR"]
                },
                'equipment': {
                    'armor': globals()[f"{prefix}ARMOR_ADDR"],
                    'weapon': globals()[f"{prefix}WEAPON_ADDR"],
                    'onhand_weapons_start': globals()[f"{prefix}ONHAND_WEAPONS_START"],
                    'inventory_start': globals()[f"{prefix}INVENTORY_START"]
                }
            }
        return crew_addrs