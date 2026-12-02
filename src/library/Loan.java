package library;

import java.io.Serializable;
import java.time.LocalDate;
import java.util.Objects;

/** A loan snapshots the item's ID and the borrower's name for a single circulation. */
public final class Loan implements Serializable {
    private static final long serialVersionUID = 1L;

    private final String itemId;
    private final String itemTitle;
    private final String itemType;
    private final String borrower;
    private final LocalDate checkoutDate;
    private final LocalDate dueDate;
    private LocalDate returnedOn;
    private int finePaid;

    public Loan(LibraryItem item, String borrower, LocalDate checkoutDate) {
        Objects.requireNonNull(item, "Item cannot be null.");
        this.itemId = item.getId();
        this.itemTitle = item.getTitle();
        this.itemType = item.getItemType();
        this.borrower = Objects.requireNonNull(borrower, "Borrower cannot be null.").trim();
        if (this.borrower.isEmpty()) throw new IllegalArgumentException("Borrower cannot be blank.");
        this.checkoutDate = Objects.requireNonNull(checkoutDate, "Checkout date cannot be null.");
        this.dueDate = checkoutDate.plusDays(item.getLoanPeriodDays());
    }

    public String getItemId() { return itemId; }
    public String getItemTitle() { return itemTitle; }
    public String getItemType() { return itemType; }
    public String getBorrower() { return borrower; }
    public LocalDate getCheckoutDate() { return checkoutDate; }
    public LocalDate getDueDate() { return dueDate; }
    public LocalDate getReturnedOn() { return returnedOn; }
    public int getFinePaid() { return finePaid; }
    public boolean isActive() { return returnedOn == null; }

    public int close(LibraryItem item, LocalDate returnDate) {
        Objects.requireNonNull(item, "Item cannot be null.");
        if (!isActive()) throw new IllegalStateException("This loan has already been closed.");
        if (returnDate.isBefore(checkoutDate)) throw new IllegalArgumentException("Return date precedes checkout date.");
        finePaid = item.calculateFine(dueDate, returnDate);
        returnedOn = returnDate;
        return finePaid;
    }
}
