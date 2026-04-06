import hashlib
import json
import time
import os
from typing import Optional, Any

class Blockchain:
    def __init__(self):
        self.chain: list[dict[str, Any]] = []
        self.file_path = "blockchain.json"
        
        # If the file exists and is not empty, load it. 
        # Otherwise, create the Genesis Block.
        if os.path.exists(self.file_path) and os.path.getsize(self.file_path) > 0:
            self.load_from_file()
        else:
            self.create_block(data="Genesis Block - BloodChain Initialized", previous_hash='0')

    def create_block(self, data: str, previous_hash: Optional[str] = None) -> dict[str, Any]:
        """Creates a new block and adds it to the chain."""
        block = {
            'index': len(self.chain) + 1,
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
            'data': data,
            'previous_hash': previous_hash or (self.chain[-1]['hash'] if self.chain else '0')
        }
        block['hash'] = self.hash_block(block)
        self.chain.append(block)
        self.save_to_file()
        return block

    def hash_block(self, block: dict[str, Any]) -> str:
        """Creates a SHA-256 hash of a block."""
        # Ensure block is sorted so the hash is consistent
        # We copy to avoid modifying the original block dictionary
        block_copy = block.copy()
        block_copy.pop('hash', None)  # Remove hash if it exists
        
        encoded_block = json.dumps(block_copy, sort_keys=True).encode()
        return hashlib.sha256(encoded_block).hexdigest()

    def save_to_file(self) -> None:
        """Persists the chain to a JSON file."""
        try:
            with open(self.file_path, "w") as f:
                json.dump(self.chain, f, indent=4)
        except IOError as e:
            print(f"Error saving blockchain: {e}")

    def load_from_file(self) -> None:
        """Loads the chain from a JSON file."""
        try:
            with open(self.file_path, "r") as f:
                self.chain = json.load(f)
        except (json.JSONDecodeError, IOError):
            # If file is corrupted or unreadable, reset to Genesis
            self.chain = []
            self.create_block(data="Genesis Block - BloodChain Initialized", previous_hash='0')

    def get_block_by_hash(self, block_hash: str) -> Optional[dict[str, Any]]:
        """Search for a block by its hash."""
        # Python 3.10 allows for efficient generator expressions
        return next((block for block in self.chain if block['hash'] == block_hash), None)

    def is_chain_valid(self) -> bool:
        """Validates the integrity of the blockchain."""
        for i in range(1, len(self.chain)):
            current = self.chain[i]
            previous = self.chain[i-1]
            
            # Verify current block hash
            if current['hash'] != self.hash_block(current):
                return False
            
            # Verify linkage
            if current['previous_hash'] != previous['hash']:
                return False
        return True