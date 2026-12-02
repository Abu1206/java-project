package library;

import java.io.Serializable;
import java.time.LocalDate;
import java.time.temporal.ChronoUnit;
import java.util.Objects;

/** Common catalogue data and circulation rules shared by every library item. */
public abstract class LibraryItem implements Serializable {
    private static final long serialVersionUID = 1L;

    private final String id;
    private final String title;
    private final String author;
    private final int loanPeriodDays;
    private boolean checkedOut;

    protected LibraryItem(String id, String title, String author, int loanPeriodDays) {
        this.id = requireText(id, "ID");
        this.title = requireText(title, "Title");
        this.author = requireText(author, "Author");
        if (loanPeriodDays < 1) {
            throw new IllegalArgumentException("Loan period must be at least one day.");
        }
        this.loanPeriodDays = loanPeriodDays;
    }

    private static String requireText(String value, String label) {
        Objects.requireNonNull(value, label + " cannot be null.");
        String clean = value.trim();
        if (clean.isEmpty()) {
            throw new IllegalArgumentException(label + " cannot be blank.");
        }
        return clean;
    }

    public String getId() { return id; }
    public String getTitle() { return title; }
    public String getAuthor() { return author; }
    public int getLoanPeriodDays() { return loanPeriodDays; }
    public boolean isCheckedOut() { return checkedOut; }
    public void setCheckedOut(boolean checkedOut) { this.checkedOut = checkedOut; }

    public abstract String getItemType();
    public abstract String getFinePolicy();
    protected abstract int getGracePeriodDays();
    protected abstract int getDailyFineNaira();
    protected abstract int getFineCapNaira();

    /** Fine rules are dispatched to each concrete item type at runtime. */
    public final int calculateFine(LocalDate dueDate, LocalDate returnedOn) {
        Objects.requireNonNull(dueDate, "Due date cannot be null.");
        Objects.requireNonNull(returnedOn, "Return date cannot be null.");
        long overdueDays = ChronoUnit.DAYS.between(dueDate, returnedOn);
        long chargeableDays = Math.max(0, overdueDays - getGracePeriodDays());
        return (int) Math.min((long) getFineCapNaira(), chargeableDays * getDailyFineNaira());
    }

    @Override
    public String toString() {
        return "%s | %-8s | %-34s | %-22s | %2d days | %s".formatted(
                id, getItemType(), title, author, loanPeriodDays, checkedOut ? "On loan" : "Available");
    }
}
