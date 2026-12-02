package library;

/** Journals have a shorter loan period and accrue fines immediately. */
public final class Journal extends LibraryItem {
    private static final long serialVersionUID = 1L;

    public Journal(String id, String title, String author) {
        super(id, title, author, 7);
    }

    @Override public String getItemType() { return "Journal"; }
    @Override public String getFinePolicy() { return "NGN 150/day, no grace period (cap NGN 7,500)"; }
    @Override protected int getGracePeriodDays() { return 0; }
    @Override protected int getDailyFineNaira() { return 150; }
    @Override protected int getFineCapNaira() { return 7_500; }
}
