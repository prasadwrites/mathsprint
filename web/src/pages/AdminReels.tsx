import DailyReel from "../components/DailyReel";
import TopBar from "../components/TopBar";

/** Admin only: make, watch and download Instagram Reels for tutors. Opened from the profile menu. */
export default function AdminReels() {
  return (
    <>
      <TopBar back={{ to: "/", label: "Home" }} />
      <main className="page">
        <h1>Instagram Reels</h1>
        <p className="muted">Make a short Reel for tutors whenever you want one, then download it and post it with the caption.</p>
        <DailyReel />
      </main>
    </>
  );
}
