package library;

import library.LibraryStore.LibraryData;

import java.io.IOException;
import java.nio.file.Path;
import java.time.DateTimeException;
import java.time.LocalDate;
import java.time.format.DateTimeParseException;
import java.util.Comparator;
import java.util.List;
import java.util.Locale;
import java.util.Scanner;

/** Terminal user interface for the library circulation system. */
public final class LibraryApp {
    private static final String RULE = "-".repeat(72);

    private final Scanner input = new Scanner(System.in);
    private final LibraryStore store;
    private LibraryData data;

    private LibraryApp(Path saveFile) throws IOException {
        store = new LibraryStore(saveFile);
        data = store.load();
    }

    public static void main(String[] args) {
        Path saveFile = Path.of(System.getProperty("user.home"), ".libra-circulate", "library-data.bin");
        try {
            LibraryApp app = new LibraryApp(saveFile);
            if (!java.nio.file.Files.exists(saveFile)) app.store.save(app.data);
            app.run();
        } catch (IOException exception) {
            System.err.println("Could not open the library data: " + exception.getMessage());
            System.err.println("Check that your user folder is writable, then restart the program.");
        }
    }

    private void run() {
        printWelcome();
        boolean running = true;
        while (running) {
            System.out.println("\n  1  Catalogue       2  Search          3  Check out an item");
            System.out.println("  4  Return an item  5  Active loans    6  Circulation history");
            System.out.println("  7  Add catalogue item                8  Fine calculator");
            System.out.println("  9  Fine policy     0  Save and exit");
            String choice = read("\n  Choose an action: ");
            try {
                switch (choice) {
                    case "1" -> showCatalogue(data.getItems());
                    case "2" -> searchCatalogue();
                    case "3" -> checkOut();
                    case "4" -> returnItem();
                    case "5" -> showActiveLoans();
                    case "6" -> showHistory();
                    case "7" -> addItem();
                    case "8" -> fineCalculator();
                    case "9" -> showFinePolicy();
                    case "0" -> running = saveAndExit();
                    default -> System.out.println("  Enter one of the listed menu numbers.");
                }
            } catch (IllegalArgumentException | DateTimeException exception) {
                System.out.println("  " + exception.getMessage());
            }
        }
    }

    private void printWelcome() {
        System.out.println("\n" + RULE);
        System.out.println("  LIBRA CIRCULATE  /  LIBRARY BOOK CIRCULATION & FINE SYSTEM");
        System.out.println(RULE);
        System.out.println("  Today: " + LocalDate.now() + "       Catalogue: " + data.getItems().size()
                + " items       Active loans: " + activeLoans().size());
        System.out.println("  Local records are saved automatically on this computer.");
    }

    private void showCatalogue(List<LibraryItem> items) {
        System.out.println("\n  CATALOGUE  /  " + items.size() + " ITEMS\n");
        if (items.isEmpty()) {
            System.out.println("  No catalogue items yet. Use Add catalogue item to create one.");
            return;
        }
        System.out.printf("  %-5s  %-9s  %-34s  %-22s  %-8s  %s%n", "ID", "TYPE", "TITLE", "AUTHOR", "LOAN", "STATUS");
        System.out.println("  " + "-".repeat(105));
        items.stream().sorted(Comparator.comparing(LibraryItem::getId, String.CASE_INSENSITIVE_ORDER))
                .forEach(item -> System.out.printf("  %-5s  %-9s  %-34s  %-22s  %2d days  %s%n",
                        item.getId(), item.getItemType(), clip(item.getTitle(), 34), clip(item.getAuthor(), 22),
                        item.getLoanPeriodDays(), item.isCheckedOut() ? "On loan" : "Available"));
    }

    private void searchCatalogue() {
        String query = read("  Search by title, author, ID, or type: ").toLowerCase(Locale.ROOT);
        List<LibraryItem> matches = data.getItems().stream()
                .filter(item -> (item.getId() + " " + item.getTitle() + " " + item.getAuthor() + " " + item.getItemType())
                        .toLowerCase(Locale.ROOT).contains(query))
                .toList();
        showCatalogue(matches);
    }

    private void checkOut() {
        String id = read("  Item ID: ");
        LibraryItem item = findItem(id);
        if (item == null) { System.out.println("  No catalogue item has that ID."); return; }
        if (item.isCheckedOut()) { System.out.println("  That item is already on loan."); return; }
        String borrower = read("  Borrower's name: ");
        if (borrower.isBlank()) { System.out.println("  Borrower's name is required."); return; }
        LocalDate today = LocalDate.now();
        Loan loan = new Loan(item, borrower, today);
        item.setCheckedOut(true);
        data.getLoans().add(loan);
        persist();
        System.out.println("\n  Checked out: " + item.getTitle());
        System.out.println("  Borrower: " + borrower + "       Checked out: " + today + "       Due: " + loan.getDueDate());
        System.out.println("  Fine rule: " + item.getFinePolicy());
    }

    private void returnItem() {
        String id = read("  Item ID to return: ");
        LibraryItem item = findItem(id);
        if (item == null) { System.out.println("  No catalogue item has that ID."); return; }
        Loan loan = data.getLoans().stream().filter(Loan::isActive)
                .filter(candidate -> candidate.getItemId().equalsIgnoreCase(id)).findFirst().orElse(null);
        if (loan == null) { System.out.println("  This item does not have an active loan."); return; }
        LocalDate returnedOn = LocalDate.now();
        int fine = loan.close(item, returnedOn);
        item.setCheckedOut(false);
        persist();
        long daysLate = Math.max(0, java.time.temporal.ChronoUnit.DAYS.between(loan.getDueDate(), returnedOn));
        System.out.println("\n  RETURN RECORDED");
        System.out.println("  Item: " + loan.getItemTitle() + "  /  Borrower: " + loan.getBorrower());
        System.out.println("  Due: " + loan.getDueDate() + "  /  Returned: " + returnedOn + "  /  Days overdue: " + daysLate);
        System.out.println("  Fine assessed: NGN " + fine + "  /  " + item.getFinePolicy());
    }

    private void showActiveLoans() {
        List<Loan> loans = activeLoans();
        System.out.println("\n  ACTIVE LOANS  /  " + loans.size() + "\n");
        if (loans.isEmpty()) { System.out.println("  There are no active loans."); return; }
        System.out.printf("  %-5s  %-9s  %-30s  %-22s  %-12s  %s%n", "ID", "TYPE", "TITLE", "BORROWER", "CHECKED OUT", "DUE DATE");
        System.out.println("  " + "-".repeat(105));
        for (Loan loan : loans) {
            String late = LocalDate.now().isAfter(loan.getDueDate()) ? "  OVERDUE" : "";
            System.out.printf("  %-5s  %-9s  %-30s  %-22s  %-12s  %s%s%n", loan.getItemId(), loan.getItemType(),
                    clip(loan.getItemTitle(), 30), clip(loan.getBorrower(), 22), loan.getCheckoutDate(), loan.getDueDate(), late);
            LibraryItem item = findItem(loan.getItemId());
            if (item != null) System.out.println("         Current estimated fine: NGN " + item.calculateFine(loan.getDueDate(), LocalDate.now()));
        }
    }

    private void showHistory() {
        System.out.println("\n  CIRCULATION HISTORY  /  " + data.getLoans().size() + " RECORDS\n");
        if (data.getLoans().isEmpty()) { System.out.println("  No circulation records yet."); return; }
        System.out.printf("  %-5s  %-9s  %-29s  %-20s  %-12s  %-12s  %s%n", "ID", "TYPE", "TITLE", "BORROWER", "CHECKED OUT", "DUE", "RETURN / FINE");
        System.out.println("  " + "-".repeat(115));
        data.getLoans().stream().sorted(Comparator.comparing(Loan::getCheckoutDate).reversed()).forEach(loan -> {
            String returned = loan.isActive() ? "Active" : loan.getReturnedOn() + " / NGN " + loan.getFinePaid();
            System.out.printf("  %-5s  %-9s  %-29s  %-20s  %-12s  %-12s  %s%n", loan.getItemId(), loan.getItemType(),
                    clip(loan.getItemTitle(), 29), clip(loan.getBorrower(), 20), loan.getCheckoutDate(), loan.getDueDate(), returned);
        });
    }

    private void addItem() {
        System.out.println("\n  ADD CATALOGUE ITEM   [B]ook  [J]ournal  [T]hesis");
        String type = read("  Item type: ").trim().toLowerCase(Locale.ROOT);
        if (!List.of("b", "book", "j", "journal", "t", "thesis").contains(type)) {
            System.out.println("  Choose Book, Journal, or Thesis."); return;
        }
        String id = read("  New unique ID: ").trim();
        if (findItem(id) != null) { System.out.println("  That ID is already in use."); return; }
        String title = read("  Title: ").trim();
        String author = read("  Author: ").trim();
        if (title.isEmpty() || author.isEmpty()) { System.out.println("  Title and author are required."); return; }
        LibraryItem item = switch (type) {
            case "b", "book" -> new Book(id, title, author);
            case "j", "journal" -> new Journal(id, title, author);
            default -> new Thesis(id, title, author);
        };
        data.getItems().add(item);
        persist();
        System.out.println("  Added " + item.getItemType() + " " + item.getId() + ". Loan period: "
                + item.getLoanPeriodDays() + " days. Fine rule: " + item.getFinePolicy());
    }

    private void fineCalculator() {
        System.out.println("\n  FINE CALCULATOR  /  simulate a return date\n");
        String id = read("  Item ID: ");
        LibraryItem item = findItem(id);
        if (item == null) { System.out.println("  No catalogue item has that ID."); return; }
        LocalDate due = readDate("  Due date (YYYY-MM-DD): ");
        LocalDate returned = readDate("  Return date (YYYY-MM-DD): ");
        if (returned.isBefore(due)) System.out.println("  This is an early return; no fine applies.");
        long daysLate = Math.max(0, java.time.temporal.ChronoUnit.DAYS.between(due, returned));
        System.out.println("\n  Item type: " + item.getItemType() + "  /  " + item.getTitle());
        System.out.println("  Days overdue: " + daysLate + "  /  Rule: " + item.getFinePolicy());
        System.out.println("  Fine: NGN " + item.calculateFine(due, returned));
    }

    private void showFinePolicy() {
        System.out.println("\n  ITEM TYPE     LOAN PERIOD     FINE POLICY");
        for (LibraryItem sample : List.of(new Book("B", "Book", "Example author"),
                new Journal("J", "Journal", "Example publisher"), new Thesis("T", "Thesis", "Example researcher"))) {
            System.out.printf("  %-13s %-15s %s%n", sample.getItemType(), sample.getLoanPeriodDays() + " days", sample.getFinePolicy());
        }
        System.out.println("\n  Fines are assessed when an item is returned. The active-loans screen shows a live estimate.");
    }

    private boolean saveAndExit() {
        persist();
        System.out.println("\n  Library saved. See you next time.");
        return false;
    }

    private List<Loan> activeLoans() { return data.getLoans().stream().filter(Loan::isActive).toList(); }
    private LibraryItem findItem(String id) {
        return data.getItems().stream().filter(item -> item.getId().equalsIgnoreCase(id.trim())).findFirst().orElse(null);
    }
    private String read(String prompt) { System.out.print(prompt); return input.nextLine(); }
    private LocalDate readDate(String prompt) {
        try { return LocalDate.parse(read(prompt).trim()); }
        catch (DateTimeParseException exception) { throw new IllegalArgumentException("Enter a date using YYYY-MM-DD format."); }
    }
    private void persist() {
        try { store.save(data); }
        catch (IOException exception) { System.out.println("  Save failed: " + exception.getMessage()); }
    }
    private static String clip(String value, int max) {
        return value.length() <= max ? value : value.substring(0, Math.max(0, max - 3)) + "...";
    }
}
