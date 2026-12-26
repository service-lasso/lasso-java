# SPEC-009: explicit link-free JRE17 Linux artifact

Active Development specification for lasso-java #9 and Core #2267.

- J1: Add a separately requested Linux x64 JRE17.0.18+8 artifact named
  `lasso-java-17.0.18+8-linux-rust.tar.gz`. Preserve normal JRE17/21 packages,
  default manifest, current pins and publication workflows. No other host or
  version is qualified by this variant.
- J2: Build a separate input profile through the existing packager without
  changing ordinary admission. Before extracting that variant input, verify
  fresh/cached archive bytes against the exact Adoptium package checksum, or
  the exact official companion checksum when existing fallback metadata has
  no digest. Reject missing, malformed or mismatched checksums. Record verified
  digest/source in variant provenance; do not weaken or silently infer trust.
- J3: Materialize only an exact audited map of the 148 legal/<module> links as
  independent ordinary files with byte-identical license contents. Targets are
  regular java.base ASSEMBLY_EXCEPTION, ADDITIONAL_LICENSE_INFO, LICENSE and
  cldr.md. Reject every unlisted link, changed target, alias, special entry,
  collision, redirected target, unsupported size or count. Never write a link
  in the variant payload; keep all notices and default payload unchanged.
- J4: Use only USTAR regular-file/directory headers and numeric ownership.
  Preserve executable bits and prove the exact bin/java regular executable.
  Bound work to 16,384 entries and 1GiB with reserve for variant metadata.
- J5: Meaningful refusal tests plus actual Java17 version/capability probes in
  an isolated host. Rehearse the unmodified native Core parser and offline warm
  cache, including tamper refusal. Label local cold archive parsing and seeded
  cache fixtures honestly: unpublished cold network acquisition and public
  catalog adoption remain separate blocked gates. No Catalog trust change.
- J6: Spec-first signed immediate pushes, distinct exact review, develop PR,
  actual applicable gates, normal eligible merge and postmerge clean closure.
  No release, promotion, publication, default transition or live migration.
