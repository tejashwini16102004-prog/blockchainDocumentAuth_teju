import hashlib
import json
from datetime import datetime, UTC


class Blockchain:
    def __init__(self):
        self.chain = [self._create_genesis_block()]
        self.document_registry = {}

    def _create_genesis_block(self):
        block = {
            "index": 0,
            "timestamp": datetime.now(UTC).isoformat(),
            "filename": "genesis",
            "document_hash": "genesis",
            "previous_hash": "0",
        }
        block["hash"] = self._calculate_hash(block)
        return block

    def _calculate_hash(self, block):
        block_without_hash = {key: value for key, value in block.items() if key != "hash"}
        block_string = json.dumps(block_without_hash, sort_keys=True).encode()
        return hashlib.sha256(block_string).hexdigest()

    def add_document(self, filename, document_hash):
        if self.is_document_registered(document_hash):
            return self.document_registry[document_hash]

        block = {
            "index": len(self.chain),
            "timestamp": datetime.now(UTC).isoformat(),
            "filename": filename,
            "document_hash": document_hash,
            "previous_hash": self.chain[-1]["hash"],
        }
        block["hash"] = self._calculate_hash(block)
        self.chain.append(block)
        self.document_registry[document_hash] = {
            "filename": filename,
            "block_index": block["index"],
            "timestamp": block["timestamp"],
            "hash": block["hash"],
        }
        return block

    def is_document_registered(self, document_hash):
        return document_hash in self.document_registry

    def is_valid_chain(self):
        for index in range(1, len(self.chain)):
            current_block = self.chain[index]
            previous_block = self.chain[index - 1]

            if current_block["previous_hash"] != previous_block["hash"]:
                return False

            if current_block["hash"] != self._calculate_hash(current_block):
                return False

        return True
