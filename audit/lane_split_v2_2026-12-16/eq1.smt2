; Direct equivalence: mutation_redc_wrong_p (vmlal P+1) vs production REDC schedule.
; Proves t', ge', out' are IDENTICAL to the production t, ge, out for all
; canonical inputs. Combined with the sealed neon_mont_mul_vec proof (unsat),
; this implies mutation_redc_wrong_p.smt2 must also answer unsat: identical
; schedules satisfy identical claims. Negated conjunction; expect unsat.
(set-option :produce-models true)
(set-logic QF_BV)

(declare-const a1 (_ BitVec 32))
(assert (bvult a1 #x78000001))
(declare-const b1 (_ BitVec 32))
(assert (bvult b1 #x78000001))
(define-fun prod_1 () (_ BitVec 64) (bvmul ((_ zero_extend 32) a1) ((_ zero_extend 32) b1)))
(define-fun m_1 () (_ BitVec 32) ((_ extract 31 0) (bvmul ((_ zero_extend 32) ((_ extract 31 0) prod_1)) ((_ zero_extend 32) #x77ffffff))))
(define-fun mp_1 () (_ BitVec 64) (bvadd prod_1 (bvmul ((_ zero_extend 32) m_1) ((_ zero_extend 32) #x78000001))))
(define-fun t_1 () (_ BitVec 32) ((_ extract 63 32) mp_1))
(define-fun ge_1 () Bool (bvuge t_1 #x78000001))
(define-fun out_1 () (_ BitVec 32) (bvsub t_1 (ite ge_1 #x78000001 #x00000000)))
(define-fun mp2_1 () (_ BitVec 64) (bvadd prod_1 (bvmul ((_ zero_extend 32) m_1) ((_ zero_extend 32) #x78000002))))
(define-fun t2_1 () (_ BitVec 32) ((_ extract 63 32) mp2_1))
(define-fun ge2_1 () Bool (bvuge t2_1 #x78000001))
(define-fun out2_1 () (_ BitVec 32) (bvsub t2_1 (ite ge2_1 #x78000001 #x00000000)))
(assert (or (not (= t_1 t2_1)) (not (= ge_1 ge2_1)) (not (= out_1 out2_1))))
(check-sat-using (then simplify bit-blast (using-params sat :random_seed 7)))
(exit)
