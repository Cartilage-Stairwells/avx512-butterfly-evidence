; Direct equivalence: mutation_redc_wrong_p (vmlal P+1) vs production REDC schedule.
; Proves t', ge', out' are IDENTICAL to the production t, ge, out for all
; canonical inputs. Combined with the sealed neon_mont_mul_vec proof (unsat),
; this implies mutation_redc_wrong_p.smt2 must also answer unsat: identical
; schedules satisfy identical claims. Negated conjunction; expect unsat.
(set-option :produce-models true)
(set-logic QF_BV)

(declare-const a3 (_ BitVec 32))
(assert (bvult a3 #x78000001))
(declare-const b3 (_ BitVec 32))
(assert (bvult b3 #x78000001))
(define-fun prod_3 () (_ BitVec 64) (bvmul ((_ zero_extend 32) a3) ((_ zero_extend 32) b3)))
(define-fun m_3 () (_ BitVec 32) ((_ extract 31 0) (bvmul ((_ zero_extend 32) ((_ extract 31 0) prod_3)) ((_ zero_extend 32) #x77ffffff))))
(define-fun mp_3 () (_ BitVec 64) (bvadd prod_3 (bvmul ((_ zero_extend 32) m_3) ((_ zero_extend 32) #x78000001))))
(define-fun t_3 () (_ BitVec 32) ((_ extract 63 32) mp_3))
(define-fun ge_3 () Bool (bvuge t_3 #x78000001))
(define-fun out_3 () (_ BitVec 32) (bvsub t_3 (ite ge_3 #x78000001 #x00000000)))
(define-fun mp2_3 () (_ BitVec 64) (bvadd prod_3 (bvmul ((_ zero_extend 32) m_3) ((_ zero_extend 32) #x78000002))))
(define-fun t2_3 () (_ BitVec 32) ((_ extract 63 32) mp2_3))
(define-fun ge2_3 () Bool (bvuge t2_3 #x78000001))
(define-fun out2_3 () (_ BitVec 32) (bvsub t2_3 (ite ge2_3 #x78000001 #x00000000)))
(assert (or (not (= t_3 t2_3)) (not (= ge_3 ge2_3)) (not (= out_3 out2_3))))
(check-sat-using (then simplify bit-blast (using-params sat :random_seed 7)))
(exit)
