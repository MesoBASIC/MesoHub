# Getting started

A package is a reusable library or resource. MesoPack runs on the computer where you write your programs. The registry is the list of packages that maintainers have accepted.

1. Open the MesoPack kit. Add its folder to PATH or use the full path to mesopack.cmd. Create a new empty project folder and open a terminal there.
2. Type `mesopack init`, then `mesopack repo add mesohub`. This tells this project where to find packages.
3. Try `mesopack search sprite` and `mesopack show sprite-manager`. Check the publisher, hardware and license. A version appears after the maintainer merges its registration.
4. Run `mesopack install sprite-manager==1.0.0`. Read the instructions with `mesopack help SpriteManager.MoveSprite`. Add `IMPORT SpriteManager` to your source.
5. Type `mesopack list` to see the result. Keep your lock and project files with your program. After the first download, try `mesopack restore --offline`. An offline copy cannot see new security warnings.

Sharing a library requires a free GitHub account. A release holds your downloadable file. A pull request asks a maintainer to review its listing. You can correct the listing in that same request. See [the submission guide](../CONTRIBUTING.md).
