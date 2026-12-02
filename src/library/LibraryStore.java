package library;

import java.io.IOException;
import java.io.ObjectInputStream;
import java.io.ObjectOutputStream;
import java.io.Serializable;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

/** Local save file for catalogue items and circulation records. */
public final class LibraryStore {
    private static final int FORMAT_VERSION = 1;
    private final Path file;

    public LibraryStore(Path file) { this.file = file; }

    public LibraryData load() throws IOException {
        if (!Files.exists(file)) return starterData();
        try (ObjectInputStream input = new ObjectInputStream(Files.newInputStream(file))) {
            Object value = input.readObject();
            if (!(value instanceof LibraryData data) || data.version != FORMAT_VERSION) {
                throw new IOException("The saved library file has an unsupported format.");
            }
            return data;
        } catch (ClassNotFoundException | RuntimeException exception) {
            throw new IOException("Could not read the saved library file: " + exception.getMessage(), exception);
        }
    }

    public void save(LibraryData data) throws IOException {
        Path parent = file.getParent();
        if (parent != null) Files.createDirectories(parent);
        Path temporary = file.resolveSibling(file.getFileName() + ".tmp");
        try (ObjectOutputStream output = new ObjectOutputStream(Files.newOutputStream(temporary))) {
            output.writeObject(data);
        }
        try {
            Files.move(temporary, file, java.nio.file.StandardCopyOption.REPLACE_EXISTING,
                    java.nio.file.StandardCopyOption.ATOMIC_MOVE);
        } catch (java.nio.file.AtomicMoveNotSupportedException exception) {
            Files.move(temporary, file, java.nio.file.StandardCopyOption.REPLACE_EXISTING);
        }
    }

    private static LibraryData starterData() {
        LibraryData data = new LibraryData();
        data.items.add(new Book("B001", "Things Fall Apart", "Chinua Achebe"));
        data.items.add(new Book("B002", "Purple Hibiscus", "Chimamanda Ngozi Adichie"));
        data.items.add(new Journal("J001", "African Studies Review", "African Studies Association"));
        data.items.add(new Journal("J002", "Journal of Computer Science", "Computing Research Group"));
        data.items.add(new Thesis("T001", "Digital Libraries in Nigeria", "A. Student"));
        data.items.add(new Thesis("T002", "Data Mining for Public Health", "B. Researcher"));
        return data;
    }

    public static final class LibraryData implements Serializable {
        private static final long serialVersionUID = 1L;
        private final int version = FORMAT_VERSION;
        private final List<LibraryItem> items = new ArrayList<>();
        private final List<Loan> loans = new ArrayList<>();

        public List<LibraryItem> getItems() { return items; }
        public List<Loan> getLoans() { return loans; }
    }
}
