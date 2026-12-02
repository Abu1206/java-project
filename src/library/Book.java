package library;

/** A book may be borrowed for two weeks and has a small grace period. */
public final class Book extends LibraryItem {
    private static final long serialVersionUID = 1L;

    public Book(String id, String title, String author) {
        super(id, title, author, 14);
    }

    @Override public String getItemType() { return "Book"; }
    @Override public String getFinePolicy() { return "NGN 100/day after 2 grace days (cap NGN 5,000)"; }
    @Override protected int getGracePeriodDays() { return 2; }
    @Override protected int getDailyFineNaira() { return 100; }
    @Override protected int getFineCapNaira() { return 5_000; }
}
