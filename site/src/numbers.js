// Every number the page shows. tests/test_site.py compares them with the files in results/.
export const PEOPLE = 100, BACK = 11, CALLS = 40;   // of 100 people, 11 come back and 40 get a call
export const FOUND = 7;                             // FairRead's 40 calls reach 7 of the 11
export const GROUP_A = 67, GROUP_B = 49, GROUP_B_AFTER = 59; // caught, out of 100 who came back
/** Ten training runs: people missed more often in the worst group than in the best, out of 100. [before, after] the fix. */
export const RUNS = [[17.0, 7.2], [11.9, 7.4], [24.2, 6.8], [18.4, 13.4], [16.4, 7.5], [18.8, 8.6], [18.4, 8.1], [16.1, 9.7], [21.1, 12.0], [21.9, 5.7]];
