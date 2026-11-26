#include "lsoda.h"

int integrate(_lsoda_f rhs, void *data, double *state, int count, double step,
              int samples, double relative_tol, double absolute_tol,
              double max_step, double *output) {
    double rtol[56], atol[56];
    for (int j = 0; j < count; ++j) {
        rtol[j] = relative_tol;
        atol[j] = absolute_tol;
    }
    struct lsoda_opt_t options = {
        .rtol=rtol, .atol=atol, .hmax=max_step, .mxstep=50000, .itask=1
    };
    struct lsoda_context_t ctx = {
        .function=rhs, .data=data, .neq=count, .state=1
    };
    if (!lsoda_prepare(&ctx, &options)) return -99;
    double time = 0;
    for (int i = 1; i <= samples; ++i) {
        int status = lsoda(&ctx, state, &time, i*step);
        if (status != 2) {
            lsoda_free(&ctx);
            return status;
        }
        for (int j = 0; j < 4; ++j) {
            output[8*(i-1)+j] = state[13*j+12];
            output[8*(i-1)+4+j] = state[13*j+11];
        }
    }
    lsoda_free(&ctx);
    return 2;
}
