; L1: the low 32 bits of (prod + m*P) are zero, where m is the Montgomery
; multiplier. This is the modular-inverse fact, isolated from the high-word
; carry argument. Expected: unsat.
(set-logic QF_BV)
(declare-const a (_ BitVec 32))
(declare-const b (_ BitVec 32))
(assert (bvult a #x78000001))
(assert (bvult b #x78000001))
(define-fun prod () (_ BitVec 64) (bvmul ((_ zero_extend 32) a) ((_ zero_extend 32) b)))
(define-fun m () (_ BitVec 32) ((_ extract 31 0) (bvmul ((_ zero_extend 32) ((_ extract 31 0) prod)) ((_ zero_extend 32) #x77ffffff))))
(define-fun mp () (_ BitVec 64) (bvadd prod (bvmul ((_ zero_extend 32) m) ((_ zero_extend 32) #x78000001))))
(assert (not (= ((_ extract 31 0) mp) #x00000000)))
(check-sat)
