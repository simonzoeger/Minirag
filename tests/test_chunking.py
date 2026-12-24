"""Tests für die Chunking-Logik und die Seitenzuordnung."""

import unittest

from rag_cli.chunking import chunk_text, chunk_document
from rag_cli.models import Chunk


class TestChunkText(unittest.TestCase):
    def test_leerer_text_liefert_leere_liste(self):
        self.assertEqual(chunk_text("", "test.pdf", 1), [])
        self.assertEqual(chunk_text("   ", "test.pdf", 1), [])

    def test_kurzer_text_ein_chunk(self):
        chunks = chunk_text("Hallo Welt", "test.pdf", 1, chunk_size=800, chunk_overlap=100)
        self.assertEqual(len(chunks), 1)
        self.assertEqual(chunks[0].text, "Hallo Welt")
        self.assertEqual(chunks[0].datei, "test.pdf")
        self.assertEqual(chunks[0].seite, 1)
        self.assertEqual(chunks[0].chunk_index, 0)

    def test_langer_text_mehrere_chunks(self):
        text = "A" * 1000  # 1000 Zeichen, chunk_size=800 → 2 Chunks
        chunks = chunk_text(text, "test.pdf", 1, chunk_size=800, chunk_overlap=100)
        self.assertEqual(len(chunks), 2)
        self.assertEqual(chunks[0].chunk_index, 0)
        self.assertEqual(chunks[1].chunk_index, 1)

    def test_ueberlappung_funktioniert(self):
        # Mit overlap=100 und size=800: step=700
        # Text der Länge 2000 → Chunks bei 0, 700, 1400, 2100(←beyond, break)
        # Chunk 1: 0-800, Chunk 2: 700-1500, Chunk 3: 1400-2000 → 3 Chunks
        text = "B" * 2000
        chunks = chunk_text(text, "test.pdf", 1, chunk_size=800, chunk_overlap=100)
        self.assertEqual(len(chunks), 3)
        # Überprüfe dass Chunk 2 mit Chunk 1 überlappt (100 Zeichen)
        self.assertEqual(chunks[0].text[-100:], chunks[1].text[:100])

    def test_overlap_groesser_als_size_fehler(self):
        with self.assertRaises(ValueError):
            chunk_text("irgendwas", "test.pdf", 1, chunk_size=100, chunk_overlap=200)

    def test_seitenzahl_bleibt_konstant(self):
        text = "C" * 2000
        chunks = chunk_text(text, "dokument.pdf", 42, chunk_size=800, chunk_overlap=100)
        for c in chunks:
            self.assertEqual(c.seite, 42)
            self.assertEqual(c.datei, "dokument.pdf")

    def test_start_index_wird_beruecksichtigt(self):
        text = "D" * 1000
        chunks = chunk_text(text, "test.pdf", 1, chunk_size=800, chunk_overlap=100, start_index=5)
        self.assertEqual(chunks[0].chunk_index, 5)
        self.assertEqual(chunks[1].chunk_index, 6)


class TestChunkDocument(unittest.TestCase):
    def test_mehrseitiges_dokument(self):
        pages = [
            (1, "Seite eins Inhalt. " * 50),
            (2, "Seite zwei Inhalt. " * 50),
            (3, "Seite drei Inhalt. " * 50),
        ]
        chunks = chunk_document(pages, "mehrseitig.pdf", chunk_size=200, chunk_overlap=20)
        self.assertGreater(len(chunks), 3)  # Jede Seite produziert mind. 1 Chunk

        # Alle Chunks von Seite 1 haben seite=1
        seite1_chunks = [c for c in chunks if c.seite == 1]
        self.assertGreater(len(seite1_chunks), 0)
        for c in seite1_chunks:
            self.assertEqual(c.seite, 1)

        # chunk_index ist global fortlaufend
        indices = [c.chunk_index for c in chunks]
        self.assertEqual(indices, list(range(len(chunks))))

    def test_seiten_werden_sortiert(self):
        #/Pages absichtlich unsortiert übergeben
        pages = [
            (3, "Dritte Seite. " * 30),
            (1, "Erste Seite. " * 30),
            (2, "Zweite Seite. " * 30),
        ]
        chunks = chunk_document(pages, "sort.pdf", chunk_size=200, chunk_overlap=20)
        seiten_reihenfolge = []
        for c in chunks:
            if not seiten_reihenfolge or seiten_reihenfolge[-1] != c.seite:
                seiten_reihenfolge.append(c.seite)
        self.assertEqual(seiten_reihenfolge, [1, 2, 3])

    def test_leere_seite_wird_uebersprungen(self):
        pages = [
            (1, "Inhalt Seite 1. " * 30),
            (2, ""),  # leere Seite
            (3, "Inhalt Seite 3. " * 30),
        ]
        chunks = chunk_document(pages, "test.pdf", chunk_size=200, chunk_overlap=20)
        seiten = {c.seite for c in chunks}
        self.assertNotIn(2, seiten)
        self.assertIn(1, seiten)
        self.assertIn(3, seiten)

    def test__chunk_enhaelt_korrekte_metadaten(self):
        pages = [(1, "Testinhalt. " * 100)]
        chunks = chunk_document(pages, "meta.pdf", chunk_size=200, chunk_overlap=20)
        for c in chunks:
            self.assertIsInstance(c, Chunk)
            self.assertEqual(c.datei, "meta.pdf")
            self.assertEqual(c.seite, 1)
            metadata = c.to_metadata()
            self.assertEqual(metadata["datei"], "meta.pdf")
            self.assertEqual(metadata["seite"], 1)
            self.assertIn("chunk_index", metadata)


if __name__ == "__main__":
    unittest.main()
