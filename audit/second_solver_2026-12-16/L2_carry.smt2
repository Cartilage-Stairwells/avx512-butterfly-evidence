; L2: the carry step, with the multiply abstracted away.
; If the low 32 bits of x are zero and m is 32 bits wide, then adding m cannot
; carry into the high word. This is the whole content of the equivalence once L1
; supplies the low-word fact. Expected: unsat.
(set-logic QF_BV)
(declare-const x (_ BitVec 64))
(declare-const m (_ BitVec 32))
(assert (= ((_ extract 31 0) x) #x00000000))
(define-fun x2 () (_ BitVec 64) (bvadd x ((_ zero_extend 32) m)))
(assert (not (= ((_ extract 63 32) x2) ((_ extract 63 32) x))))
(check-sat)
