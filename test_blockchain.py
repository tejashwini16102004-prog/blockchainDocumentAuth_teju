from blockchain import Blockchain


def test_blockchain_tracks_documents_and_validates_chain():
    blockchain = Blockchain()

    first = blockchain.add_document("doc1.pdf", "abc123")
    second = blockchain.add_document("doc2.pdf", "def456")

    assert first["index"] == 1
    assert second["index"] == 2
    assert blockchain.is_document_registered("abc123") is True
    assert blockchain.is_document_registered("missing") is False
    assert len(blockchain.chain) == 3
    assert blockchain.is_valid_chain() is True

    blockchain.chain[1]["hash"] = "tampered"
    assert blockchain.is_valid_chain() is False
