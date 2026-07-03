import { rm } from "node:fs/promises";

for (const path of ["dist", "dist-electron"]) {
  await rm(path, { recursive: true, force: true });
}
