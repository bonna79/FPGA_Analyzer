# Third-party projects and tools

The Python application and original educational HDL fixtures embedded in it are the project source. No external reference HDL or external tool binaries are redistributed in this source package. The following projects are referenced by the program or used as separate tools. Their licenses apply to their own code; consult the actual license and file headers at the downloaded revision, not just this summary. Retain all applicable notices if redistributing downloaded source, copied working files or generated artifacts.

| Reference | License at the inspected repository root | Upstream |
| --- | --- | --- |
| Secworks AES | BSD-2-Clause, Joachim Strömbergson | https://github.com/secworks/aes |
| Secworks SHA-256 | BSD-2-Clause, Joachim Strömbergson | https://github.com/secworks/sha256 |
| Secworks XTEA | BSD-2-Clause, Joachim Strömbergson | https://github.com/secworks/xtea |
| JTCORES / CPS2 FN1 reference | GNU GPL version 3 at repository root; individual file headers may have additional notices | https://github.com/jotego/jtcores (program downloads https://github.com/bonna79/jtcores) |

The program downloads public reference sources from the `master` branch and records revisions/hashes during Step 3. References are not permanently pinned by the program. Step 2's optional raw-file download records hashes. The local XTEA educational reference is separate from the Secworks implementation. FN1 is only one part of the CPS2 cipher network.

External dependencies are not shipped here: Python and Tkinter/Tcl/Tk (https://www.python.org, https://www.tcl-lang.org), Yosys (https://github.com/YosysHQ/yosys), Git (https://git-scm.com), and PyInstaller (https://github.com/pyinstaller/pyinstaller). Each retains its own license; PyInstaller includes a distribution exception. If distributing a built application, review and include the notices required for the bundled runtime and dependencies.
