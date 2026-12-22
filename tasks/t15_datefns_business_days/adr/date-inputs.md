# Treat input dates as caller-owned values

Date-fns functions normalize their date arguments through the shared
`toDate` helper. It clones `Date` objects before date arithmetic so calling a
function does not change the date retained by its caller. Apply changes to the
normalized copy, including in special cases.

Source: the normalization contract in `src/toDate/index.js` and the
existing non-mutation test in `src/addBusinessDays/test.js`.
