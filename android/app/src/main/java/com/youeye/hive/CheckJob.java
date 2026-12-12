package com.youeye.hive;

import android.app.job.JobParameters;
import android.app.job.JobService;

public class CheckJob extends JobService {
    @Override public boolean onStartJob(JobParameters params) {
        new Thread(() -> { Hive.check(this); jobFinished(params, false); }).start();
        return true;
    }
    @Override public boolean onStopJob(JobParameters params) { return true; }
}
