import { execSync } from "node:child_process";
import { resolve } from "node:path";

// Before each run the demo data goes back to the start.
export default function globalSetup() {
  const root = resolve(import.meta.dirname, "..");
  execSync("docker compose exec -T backend python manage.py seed_demo --reset", { cwd: root, stdio: "inherit" });
}
