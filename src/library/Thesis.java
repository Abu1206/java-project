package library;

/** Theses have an extended loan period, grace period, and higher daily fine. */
public final class Thesis extends LibraryItem {
    private static final long serialVersionUID = 1L;

    public Thesis(String id, String title, String author) {
        super(id, title, author, 30);
    }

    @Override public String getItemType() { return "Thesis"; }
    @Override public String getFinePolicy() { return "NGN 250/day after 7 grace days (cap NGN 10,000)"; }
    @Override protected int getGracePeriodDays() { return 7; }
    @Override protected int getDailyFineNaira() { return 250; }
    @Override protected int getFineCapNaira() { return 10_000; }
}
