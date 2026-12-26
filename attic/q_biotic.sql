-- edges around chintal's chain: quintal(fr)=312221, quintal(fro)=312223, قنطار(ar)=2449135, chintal(ro)=8176353
SELECT ed.source_line_no, es.word AS src, es.lang_code AS sl,
       ed.target_line_no, et.word AS tgt, et.lang_code AS tl,
       ed.relation, ed.role
FROM edges ed
JOIN entries es ON es.line_no = ed.source_line_no
JOIN entries et ON et.line_no = ed.target_line_no
WHERE (ed.source_line_no IN (312221, 312223, 2449135, 8176353, 9216349, 3273562, 3273561))
   OR (ed.target_line_no IN (312221, 312223, 2449135, 8176353))
ORDER BY ed.source_line_no, ed.target_line_no;
